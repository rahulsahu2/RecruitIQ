"""Current job and domain keywords from resume text."""
from app.cv import current_job, keywords


def job(text):
    return current_job([x.strip() for x in text.splitlines() if x.strip()], text)


expected = ('HDFC Bank', 'Branch Manager')
for text in [
    'Work Experience\nBranch Manager at HDFC Bank (Apr 2021 - Present)\nAxis Bank | Officer\n2018 - 2021',
    'HDFC Bank | Branch Manager\nApril 2021 to Till Date',
    'Experience\nHDFC Bank\nBranch Manager\n04/2021 - Present',
    'I am currently working with HDFC Bank as Branch Manager since 2021.',
    'Branch Manager, HDFC Bank, Since April 2021',
]:
    assert job(text) == expected, (text, job(text))
assert job('Education\nB.Com 2015 - 2018\nAxis Bank Officer 2018 - 2021') == ('', '')

found = keywords('Retail Branch Banking, branch   operations and Branch Handling. Gold loans, NRI desk.', ['NRI desk', 'Python'])
assert found == ['Retail Branch Banking', 'Branch Banking', 'Branch Handling', 'Branch Operations', 'NRI desk'], found
print('PASS: current company, designation and domain keywords')
