/* Approved ATS input forms. Saves core and additional details in one transaction. */
(() => {
  const definitions = {
    client: [
      ['Client Details', [['locations_handled','Locations Handled (comma separated)'],['onboarding_date','Client Onboarding Date','date']]],
      ['Primary SPOC Details', [['primary_name','Primary SPOC Name'],['primary_designation','SPOC Designation'],['primary_email','SPOC Email ID','email'],['primary_phone','SPOC Contact Number']]],
      ['Escalation Contact Details', [['escalation_name','Reporting Manager / Escalation Contact Name'],['escalation_designation','Designation'],['escalation_email','Email ID','email'],['escalation_phone','Contact Number']]],
      ['Account Management', [['submission_format','Client Submission Format',['Standard CV','Client Template','Spreadsheet','Portal','Other']]]],
      ['Contract & Documentation', [['agreement_start','Agreement Start Date','date'],['agreement_end','Agreement End Date (optional)','date'],['agreement_status','Agreement Status',['Draft','Pending Signature','Signed','Active','Expired','Terminated']]]]
    ],
    job: [
      ['Job Details', [['requirement_owner','HR / Requirement Owner',[]],['sub_locations','Sub-locations (comma separated)'],['age_min','Minimum Age (optional)','number'],['age_max','Maximum Age (optional)','number'],['jd_url','Job Description URL','url'],['recruitment_requirement','Recruitment Scope',['CV Submission','Interview Line-up','Both']],['cvs_required','Number of CVs Required','number'],['received_date','Job Received Date','date'],['tat','Turnaround Time','number'],['tat_unit','TAT Unit',['Hours','Days']],['requirement_type','Job Type',['New Job','Replacement','Additional Headcount','Backfill']]]],
      ['Interview Defaults', [['interview_date','Interview Date','date'],['interview_time','Interview Time','time'],['interview_mode','Interview Mode',['Online','In-person','Telephonic']],['interview_location','Interview Location'],['meeting_link','Meeting Link','url'],['interviewer_name','Interviewer Name'],['interviewer_designation','Interviewer Designation'],['interview_round','Interview Round',['HR','Technical','Managerial','Final','Other']]]]
    ],
    candidate: [['Candidate Details', [['gender','Gender (optional)',['Female','Male','Non-binary','Prefer not to say','Self-described']],['dob','Date of Birth (optional)','date'],['highest_qualification','Highest Qualification'],['resume_url','Resume / CV URL','url']]]]
  };
  const esc = x => String(x ?? '').replace(/[&<>"']/g, c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  function field([key,label,type],value='') {
    const control=Array.isArray(type)?`<select name="ats_${key}"><option value="">Select</option>${[...new Set([...type,...(value?[value]:[])])].map(x=>`<option ${x===value?'selected':''}>${esc(x)}</option>`).join('')}</select>`:`<input name="ats_${key}" type="${type||'text'}" value="${esc(value)}" ${type==='number'?'min="0" step="1"':''}>`;
    return `<label class="field">${esc(label)}${control}</label>`;
  }
  function organize(form,panel,kind){
    const layouts={
      client:[['1. Client Details',['name','industry','ats_locations_handled','ats_onboarding_date']],['2. Primary SPOC Details',['ats_primary_name','ats_primary_designation','ats_primary_email','ats_primary_phone']],['3. Escalation Contact Details',['ats_escalation_name','ats_escalation_designation','ats_escalation_email','ats_escalation_phone']],['4. Account Management',['account_manager','ats_submission_format','upload:Submission Template','status','remarks']],['5. Contract & Documentation',['upload:Agreement','ats_agreement_start','ats_agreement_end','ats_agreement_status','upload:Other']]],
      job:[['Job',['client_id','ats_requirement_owner','title','required_skills','preferred_skills','location','ats_sub_locations','openings','min_experience','max_experience','min_ctc','max_ctc','ats_age_min','ats_age_max','recruiter','ats_co_recruiters','upload:Job Description','ats_jd_url','ats_recruitment_requirement','ats_cvs_required','ats_interview_date','ats_interview_time','ats_interview_mode','ats_interview_location','ats_meeting_link','ats_interviewer_name','ats_interviewer_designation','ats_interview_round','ats_received_date','ats_tat','ats_tat_unit','priority','ats_requirement_type','remarks']]],
      candidate:[['Candidate Details',['first_name','last_name','email','phone','ats_gender','ats_dob','ats_highest_qualification','city','state','country','total_experience','current_company','designation','current_ctc','expected_ctc','notice_period','recruiter','ats_co_recruiters','upload:Resume','ats_resume_url','source']]]
    };
    const nodes=new Map();
    form.querySelectorAll('[name], [data-ats-category]').forEach(input=>{const key=input.dataset.atsCategory?'upload:'+input.dataset.atsCategory:input.name;const wrapper=input.closest('.field');if(wrapper&&!nodes.has(key))nodes.set(key,wrapper);});
    const metadata=panel.querySelector('p.muted'),documents=panel.querySelector('.ats-documents'),result=panel.querySelector('.ats-result');
    const fragment=document.createDocumentFragment();fragment.append(metadata);
    for(const [heading,keys] of layouts[kind]){
      const section=document.createElement('fieldset');section.innerHTML=`<legend>${heading}</legend><div class="formgrid"></div>`;
      const grid=section.querySelector('.formgrid');for(const key of keys){const node=nodes.get(key);if(node){grid.append(node);nodes.delete(key);}}
      fragment.append(section);
    }
    if(kind==='candidate'){
      const provenance=document.createElement('p');provenance.className='ats-created muted';
      provenance.textContent=`Created On: ${form.dataset.createdAt||'Recorded automatically on save'} · Created By: ${form.dataset.createdBy||me?.full_name||me?.username||'Current user'}`;
      fragment.append(provenance);
    }
    const remaining=[...new Set(nodes.values())].filter(node=>!fragment.contains(node));
    if(remaining.length){const extra=document.createElement('details');extra.className='ats-additional';extra.innerHTML='<summary>Additional operational fields (existing information preserved)</summary><div class="formgrid"></div>';remaining.forEach(node=>extra.querySelector('div').append(node));fragment.append(extra);}
    const documentSection=document.createElement('fieldset');documentSection.innerHTML='<legend>Saved attachments</legend>';documentSection.append(documents);fragment.append(documentSection,result);panel.replaceChildren(fragment);
    if(kind==='job'){
      const count=form.querySelector('[name="ats_tat"]');count.placeholder='e.g. 2';
      const help=document.createElement('small');help.className='muted';help.textContent='Enter a number, then choose Hours or Days. Example: 2 Days.';count.after(help);
    }
  }
  // HR / Requirement Owner comes from the chosen client's people; extra recruiters are tick boxes.
  async function jobPeople(form,panel,extra,users){
    const choices=await api('/api/tracker/choices').catch(()=>({clients:{}}));
    const owner=panel.querySelector('[name="ats_requirement_owner"]'),client=form.querySelector('[name="client_id"]');
    const fill=current=>{
      const names=[...new Set([...(choices.clients[client?.value||'null']||[]),...(current?[current]:[])])];
      owner.innerHTML='<option value="">Select</option>'+names.map(x=>`<option ${x===current?'selected':''}>${esc(x)}</option>`).join('')+'<option value="__add__">+ Add new…</option>';
    };
    fill(extra.requirement_owner||'');
    client?.addEventListener('change',()=>fill(''));
    owner.addEventListener('change',()=>{if(owner.value!=='__add__')return;const name=(prompt('Add new HR / requirement owner')||'').trim().slice(0,160);if(name)fill(name);else owner.value='';});
    coRecruiters(panel,extra,users);
  }
  function coRecruiters(panel,extra,users){
    const chosen=new Set(String(extra.co_recruiters||'').split('\n').filter(Boolean));
    const box=document.createElement('div');box.className='field';
    box.innerHTML='<label>Additional Recruiters</label><div class="check-list">'+[...new Set([...users.map(u=>u.name),...chosen])].map(x=>`<label><input type="checkbox" value="${esc(x)}" ${chosen.has(x)?'checked':''}> ${esc(x)}</label>`).join('')+'</div><input type="hidden" name="ats_co_recruiters">';
    const hidden=box.querySelector('input[type="hidden"]'),sync=()=>{hidden.value=[...box.querySelectorAll('input[type="checkbox"]:checked')].map(x=>x.value).join('\n');};
    sync();box.addEventListener('change',sync);panel.querySelector('.formgrid').append(box);
  }
  async function enhance(kind,id) {
    const forms=[...document.querySelectorAll(`#${kind}Form`)]; const form=forms.at(-1);
    if(!form || form.dataset.atsReady)return; form.dataset.atsReady='1';
    const [stored,users]=await Promise.all([id?api(`/api/ats/${kind}/${id}`):Promise.resolve({data:{}}),api('/api/ats/users')]);
    const extra=stored.data||{};
    form.dataset.createdAt=stored.created_at||'';form.dataset.createdBy=stored.created_by||'';
    const panel=document.createElement('div');panel.className='full ats-inputs';panel.style.gridColumn='1 / -1';
    panel.innerHTML=`<p class="muted">${kind==='client'?'Client ID':kind==='job'?'Job ID':'Candidate ID'}: ${esc(stored.code||'Assigned automatically on save')}${stored.created_at&&kind!=='candidate'?' · Created On: '+esc(stored.created_at):''}</p>`+definitions[kind].map(([heading,fields])=>`<fieldset><legend>${heading}</legend><div class="formgrid">${fields.map(f=>field(f,extra[f[0]])).join('')}</div></fieldset>`).join('');
    const uploads=kind==='client'?[['Agreement','Signed Agreement / Contract'],['Submission Template','Client Submission Template'],['Other','Additional Documents']]:kind==='job'?[['Job Description','Job Description File']]:[['Resume','Resume / CV']];
    panel.innerHTML+=`<fieldset><legend>Attachments</legend>${uploads.map(([category,label])=>`<label class="field">${label}<input type="file" data-ats-category="${category}" accept=".pdf,.doc,.docx,.txt,.rtf,.xls,.xlsx,.csv,.png,.jpg,.jpeg" multiple><small class="muted">Attachments: PDF, DOC, DOCX, TXT, RTF, XLS, XLSX, CSV, PNG, JPG. Multiple files allowed. Resume extraction separately supports PDF/DOCX.</small></label>`).join('')}<div class="ats-documents"></div></fieldset><p class="ats-result" role="status"></p>`;
    form.insertBefore(panel,form.querySelector('.actions.full'));
    if(kind==='candidate') {
      const qualifications=id?await api(`/api/candidates/${id}/education`):[];
      const names=[...new Set(['High School','Diploma','B.A.','B.Com','B.Sc.','BCA','B.E.','B.Tech','MCA','M.Sc.','MBA','PhD',...qualifications.map(x=>x.degree)])];
      const input=form.querySelector('[name="ats_highest_qualification"]');const list=document.createElement('datalist');list.id='atsDegrees'+Date.now();list.innerHTML=names.map(x=>`<option value="${esc(x)}">`).join('');input.setAttribute('list',list.id);input.after(list);
      const notice=form.querySelector('[name="notice_period"]');if(notice){const dl=document.createElement('datalist');dl.id='atsNotice'+Date.now();dl.innerHTML=[0,7,15,30,45,60,90].map(x=>`<option value="${x}">${x===0?'Immediate':x+' days'}</option>`).join('');notice.setAttribute('list',dl.id);notice.after(dl);}
    }
    const labels={name:'Client Name',industry:'Industry / Segment',phone:'Contact Number',source:'Candidate Source',openings:'Number of Positions',location:'Primary Job Location',total_experience:'Total Experience (Years)',city:kind==='candidate'?'Current Location / City':'City',remarks:kind==='job'?'Remarks / Special Instructions':'Remarks',required_skills:'Mandatory Skills (comma separated)',preferred_skills:'Preferred Skills (comma separated)',recruiter:'Primary Recruiter'};
    for(const [key,label] of Object.entries(labels)){const input=form.querySelector(`[name="${key}"]`);const node=input?.closest('.field')?.querySelector('label');if(node)node.textContent=label;}
    for(const key of ['recruiter','account_manager']){const input=form.querySelector(`[name="${key}"]`);if(!input)continue;const value=input.value;const select=document.createElement('select');select.name=key;select.innerHTML='<option value="">Unassigned</option>'+[...new Set([...users.map(u=>u.name),...(value?[value]:[])])].map(x=>`<option ${x===value?'selected':''}>${esc(x)}</option>`).join('');input.replaceWith(select);}
    if(kind==='client'){const input=form.querySelector('[name="industry"]');if(input){const list=document.createElement('datalist');list.id='atsIndustry'+Date.now();list.innerHTML=['IT / Software','BFSI','Healthcare','Manufacturing','Retail','Telecom','Education','Logistics','Other'].map(x=>`<option value="${x}">`).join('');input.setAttribute('list',list.id);input.after(list);}}
    if(kind==='client'){const input=form.querySelector('[name="status"]');const select=document.createElement('select');select.name='status';select.innerHTML=[...new Set(['Active','Inactive','On Hold',input.value].filter(Boolean))].map(value=>`<option ${value===input.value?'selected':''}>${esc(value)}</option>`).join('');input.replaceWith(select);}
    const tatLabel=form.querySelector('[name="ats_tat"]')?.closest('label');if(tatLabel)tatLabel.firstChild.textContent='TAT — Number of hours / days';
    if(kind==='job')await jobPeople(form,panel,extra,users);
    if(kind==='candidate')coRecruiters(panel,extra,users);
    organize(form,panel,kind);
    let recordId=id;const done=new Set();
    async function documents(){if(!recordId)return;const rows=await api('/api/documents');panel.querySelector('.ats-documents').innerHTML=rows.filter(x=>(x.entity_type===kind&&x.entity_id===recordId)||(kind==='candidate'&&x.candidate_id===recordId)).map(x=>`<p><a href="/api/documents/${x.id}/download" target="_blank" rel="noopener">${esc(x.filename)}</a> · ${esc(x.category)}</p>`).join('');}
    if(hasPerm('documents.view'))await documents().catch(error=>{panel.querySelector('.ats-documents').textContent='Document list unavailable: '+error.message;});
    form.onsubmit=async event=>{
      event.preventDefault();const result=panel.querySelector('.ats-result'),button=form.querySelector('button.primary');button.disabled=true;result.textContent='Saving…';
      try {
        const values=Object.fromEntries(new FormData(form));const core={},extras={};
        for(const [key,value] of Object.entries(values)){if(key.startsWith('ats_'))extras[key.slice(4)]=value;else if(typeof value==='string')core[key]=value;}
        for(const key of ['total_experience','relevant_experience','current_ctc','expected_ctc','notice_period','client_id','min_experience','max_experience','min_ctc','max_ctc','openings','notice_requirement','sla_submission_hours','sla_feedback_hours','branch_id','department_id'])if(key in core)core[key]=core[key]===''?null:Number(core[key]);
        if(kind==='candidate')core.do_not_contact=form.querySelector('[name="do_not_contact"]')?.checked||false;
        const response=await api('/api/ats/'+kind,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({record_id:recordId,core,extra:extras})});recordId=response.id;
        if(response.existing)alert(`Candidate already exists (${response.code}). No duplicate was created; only empty fields were filled and any files are attached to that record.`);
        for(const input of panel.querySelectorAll('[data-ats-category]'))for(const file of input.files){if(done.has(file))continue;result.textContent='Record saved. Uploading '+file.name+'…';const fd=new FormData();fd.append('entity_type',kind);fd.append('entity_id',recordId);fd.append('category',input.dataset.atsCategory);fd.append('file',file);await api('/api/documents/upload',{method:'POST',body:fd});done.add(file);}
        if(hasPerm('documents.view'))await documents();
        const saved=await api(`/api/ats/${kind}/${recordId}`);
        panel.querySelector('p.muted').textContent=`${kind==='client'?'Client ID':kind==='job'?'Job ID':'Candidate ID'}: ${saved.code}${saved.created_at&&kind!=='candidate'?' · Created On: '+saved.created_at:''}`;
        if(kind==='candidate')panel.querySelector('.ats-created').textContent=`Created On: ${saved.created_at} · Created By: ${saved.created_by||'Unknown'}`;
        if(kind==='client'&&document.querySelector('#clientQ'))await loadClients();
        if(kind==='job'&&document.querySelector('#jobQ'))await loadJobs();
        result.textContent='All details and attachments saved. You can continue editing here.';
      } catch(error){result.textContent=(recordId?'Record exists; retry saves this same record. ':'')+(error.message||error);} finally {button.disabled=false;}
    };
  }
  for(const [kind,name] of [['client','openClient'],['job','openJob'],['candidate','openCandidate']]){
    const original=window[name];window[name]=async function(id,...rest){await original.call(this,id,...rest);try{await enhance(kind,id);}catch(e){const form=[...document.querySelectorAll(`#${kind}Form`)].at(-1);if(form)form.onsubmit=event=>{event.preventDefault();alert('Close and reopen this form before saving: ATS inputs did not load.');};alert('Could not load ATS inputs: '+e.message);}};
  }
  const originalInterview=window.openInterview;
  window.openInterview=async function(id,...args){await originalInterview.call(this,id,...args);if(id)return;const form=[...document.querySelectorAll('#interviewForm')].at(-1);const select=form?.querySelector('[name="job_candidate_id"]');if(!select)return;
    if(args[0]!=null)select.value=String(args[0]);
    const jobs=await api('/api/jobs');const links=(await Promise.all(jobs.map(async j=>(await api(`/api/jobs/${j.id}/candidates`)).map(c=>({id:c.id,job:j.id}))))).flat();
    let version=0;
    const apply=async()=>{
      const current=++version,link=links.find(x=>x.id===Number(select.value));if(!link)return;
      const {data:d}=await api(`/api/ats/job/${link.job}`);if(current!==version)return;
      const values={scheduled_at:d.interview_date?d.interview_date+'T'+(d.interview_time||'09:00'):'',mode:{'In-person':'Offline','Telephonic':'Phone'}[d.interview_mode]||d.interview_mode||'Online',location:d.interview_location||'',meeting_link:d.meeting_link||'',interviewer:[d.interviewer_name,d.interviewer_designation].filter(Boolean).join(' — '),round:d.interview_round||'Interview'};
      for(const [key,value] of Object.entries(values)){const input=form.querySelector(`[name="${key}"]`);if(!input)continue;if(input.tagName==='SELECT'&&![...input.options].some(o=>o.value===value))input.add(new Option(value,value));input.value=value;}
    };select.addEventListener('change',()=>apply().catch(console.error));await apply();
  };
  pages.clients=['Clients / Onboarding','Client details, contacts and agreements'];pages.jobs=['Jobs','Jobs and candidate pipeline'];
  document.querySelector('[data-page="clients"]').textContent='▣ Clients / Onboarding';document.querySelector('[data-page="jobs"]').textContent='▤ Jobs';
  const originalProfile=window.viewCandidate;
  window.viewCandidate=async function(id){await originalProfile.call(this,id);const profile=[...document.querySelectorAll('.recruitiq-modal .profile-head')].at(-1)?.parentElement;if(!profile)return;const [{data},person]=await Promise.all([api(`/api/ats/candidate/${id}`),api(`/api/candidates/${id}`)]);const team=document.createElement('p');team.className='profile-recruiters';team.innerHTML=`<b>Recruiters:</b> ${esc((person.recruiters||[]).join(', ')||'Unassigned')}`;const head=[...profile.querySelectorAll('.profile-head')].at(-1);(head.children[1]||head).append(team);const section=document.createElement('section');section.className='card';section.innerHTML='<h3>Candidate Details</h3><table><tbody>'+definitions.candidate[0][1].map(([key,label])=>`<tr><th>${esc(label)}</th><td>${esc(data[key]||'Not provided')}</td></tr>`).join('')+'</tbody></table>';profile.querySelector('.profile-head').after(section);for(const heading of profile.querySelectorAll('h3'))if(heading.textContent==='Academic Qualifications')heading.textContent='Education, Certifications & Courses';};
})();
