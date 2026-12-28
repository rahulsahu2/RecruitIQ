"""Current company / designation and domain keywords from resume text. Suggestions only; the recruiter reviews them."""
import re

# Sales, banking and operations terms the general skills list does not cover. Specific phrases count, not single words.
KEYWORDS = [
    'Retail Branch Banking', 'Branch Banking', 'Retail Banking', 'Branch Management', 'Branch Handling', 'Branch Operations',
    'Branch Sales', 'Team Management', 'Team Handling', 'People Management', 'Relationship Management', 'Wealth Management',
    'Priority Banking', 'Corporate Banking', 'SME Banking', 'CASA', 'Liabilities', 'Fixed Deposit', 'Retail Assets',
    'Home Loan', 'Loan Against Property', 'Personal Loan', 'Business Loan', 'Auto Loan', 'Gold Loan', 'Credit Cards',
    'Mortgage', 'Collections', 'Credit Analysis', 'Underwriting', 'KYC', 'AML', 'Third Party Products', 'Cross Selling',
    'Mutual Funds', 'Life Insurance', 'General Insurance', 'Business Development', 'Sales Management', 'Channel Sales',
    'Area Management', 'P&L Management', 'Audit and Compliance', 'Customer Service', 'Cash Management',
]

_ROLE = re.compile(r'\b(manager|officer|executive|head|lead|engineer|developer|analyst|consultant|associate|specialist|'
                   r'director|president|supervisor|coordinator|accountant|recruiter|administrator|architect|designer|'
                   r'trainee|teller|cashier|avp|vp|bm|abm|dbm)\b', re.I)
_MONTH = r'(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\.?'
_NOW = re.compile(r'\b(?:till\s*(?:date|now)|to\s*date|present|current(?:ly)?)\b', re.I)
_PERIOD = re.compile(
    rf'\(?\s*(?:(?:from|since)\s+)?(?:{_MONTH}|\d{{1,2}}[/.])?\s*[\'’]?(?:19|20)?\d{{2}}\s*(?:-|–|—|to)\s*'
    rf'(?:present|current|till\s*date|till\s*now|to\s*date)\s*\)?|\(?\s*since\s+(?:{_MONTH})?\s*(?:19|20)\d{{2}}\s*\)?', re.I)
_SENTENCE = re.compile(
    r'(?:currently|presently)\s+(?:working|employed|associated)\s+(?P<rest>[^\n.]{5,160})|'
    r'\bworking\s+(?P<rest2>(?:as|with|at|in)\b[^\n.]{5,160}?\bsince\b)', re.I)


def _clean(value):
    return re.sub(r'\s+', ' ', value or '').strip(' ,.;:|-–—()•')


def _split(line):
    """'Branch Manager at HDFC Bank', 'HDFC Bank | Branch Manager' and similar -> (company, designation)."""
    line = _clean(line)
    at = re.match(r'(.{3,60}?)\s+(?:at|with|@)\s+(.{2,70})$', line, re.I)
    if at and _ROLE.search(at[1]):
        return _clean(at[2]), _clean(at[1])
    parts = [_clean(p) for p in re.split(r'\s*\|\s*|\s+[-–—]\s+|\s*,\s*', line) if _clean(p)]
    role = next((p for p in parts if _ROLE.search(p) and len(p) <= 70), '')
    other = next((p for p in parts if p != role and 2 <= len(p) <= 70 and not _ROLE.search(p)), '')
    return other, role


def current_job(lines, text):
    """Company and designation of the job the resume says is still running; blanks when it does not say."""
    sentence = _SENTENCE.search(re.sub(r'\s+', ' ', text))
    if sentence:
        rest = re.split(r'\b(?:since|from)\b', sentence['rest'] or sentence['rest2'], flags=re.I)[0]
        role = re.search(r'\bas\s+(?:an?\s+)?(.+?)(?=\s+(?:with|at|in)\b|$)', rest, re.I)
        company = re.search(r'\b(?:with|at|in)\s+(.+?)(?=\s+as\b|$)', rest, re.I)
        if role and company:
            return _clean(company[1]), _clean(role[1])
    for index, line in enumerate(lines):
        if not (_PERIOD.search(line) or (_NOW.search(line) and re.search(r'(?:19|20)\d{2}', line))):
            continue
        company, role = _split(_PERIOD.sub('', line))
        # Company and title are often on the one or two lines above (sometimes below) the dates.
        for other in (index - 1, index - 2, index + 1):
            if company and role:
                break
            if not 0 <= other < len(lines) or len(lines[other]) > 90 or lines[other].endswith('.'):
                continue
            if re.fullmatch(r'(?i)(?:work|professional|employment)?\s*(?:experience|history)\s*:?', lines[other]):
                continue
            c, r = _split(_PERIOD.sub('', lines[other]))
            if not c and not r:
                c = _clean(lines[other])
            company, role = company or c, role or r
        if company or role:
            return company, role
    return '', ''


def keywords(text, extra=()):
    """Domain phrases present in the resume; `extra` is the skills asked for by jobs in the system."""
    flat = re.sub(r'\s+', ' ', text)
    found = {}
    for word in [*KEYWORDS, *extra]:
        word = word.strip()
        if 2 <= len(word) <= 60 and re.search(r'(?<!\w)' + re.escape(word) + r'(?!\w)', flat, re.I):
            found.setdefault(word.lower(), word)
    return list(found.values())
