const $ = id => document.getElementById(id)
const node = (parent, tag, text, cls) => {
  const el = document.createElement(tag)
  if (text !== undefined) el.textContent = text
  if (cls) el.className = cls
  parent.append(el)
  return el
}
async function api(path, opts) {
  const response = await fetch(path, opts)
  const data = await response.json()
  if (!response.ok) throw Error(data.error || 'Please try again later.')
  return data
}
function meter(root, percent) {
  const bar = node(root, 'div', undefined, 'meter')
  node(bar,'i').style.width = Math.min(percent,100)+'%'
}
function rank(root, title, rows) {
  node(root,'h3',title)
  if (!rows.length) node(root,'small','No matching words.')
  let target = root
  rows.forEach(([label,n],i) => {
    if (i===5) {
      target=node(root,'details')
      node(target,'summary','Show '+(rows.length-5)+' more')
    }
    const line=node(target,'div',undefined,'rank')
    node(line,'span',label)
    meter(line,n*100/rows[0][1])
    node(line,'b',n)
  })
}
function display(data) {
  const limit=Number($('limit').value)
  const fits=data.drafts.filter(r=>r.metrics.words<=limit).length
  $('verdict').textContent= fits+' of '+data.drafts.length+' within the '+limit+'-word budget. Each file is counted separately here.'
  $('matrix').replaceChildren()
  const labels={new:'New analysis',cached:'Cache hit',joined:'Shared analysis',duplicate:'Duplicate in batch'}
  for(const draft of data.drafts) {
    const m=draft.metrics, left=limit-m.words
    const card=node($('matrix'),'article')
    node(card,'div',labels[draft.mode],'statusline')
    node(card,'h2',draft.name)
    const box=node(card,'div',undefined,left<0?'over':'fit')
    node(box,'div',m.words+' words','readout')
    meter(box,100*m.words/limit)
    node(box,'small',(left>=0?left+' words spare':-left+' words over')+' · '+m.sentences+' sentences')
    if(m.lengths) {
      node(card,'h3','Sentence lengths in words')
      const group=node(card,'div',undefined,'three')
      for(const [k,label] of [['mean','Mean'],['median','Median'],['sd','Pop. SD']]) {
        const col=node(group,'div')
        const val=m.lengths[k]
        node(col,'b',val===null?'—':Number(val.toFixed(2)))
        node(col,'small',label)
      }
    }
    if(m.terms)rank(card,'Word frequency',m.terms)
    if(m.openings)rank(card,'Sentence openings',m.openings)
  }
  $('desk').hidden=true
  $('results').hidden=false
  window.scrollTo(0,0)
  $('save').onclick = () => {
    const link=document.createElement('a')
    link.href=URL.createObjectURL(new Blob([JSON.stringify(data.drafts,null,2)],{type:'application/json'}))
    link.download='vellum-drafts.json'
    link.click()
    setTimeout(()=>URL.revokeObjectURL(link.href),3000)
  }
}
if ($('measure')) {
  let sample=false, files=[]
  function choose(items=[], demo=false) {
    files=[...items]
    sample=demo
    $('clear').hidden=!demo && !files.length
    $('summary').textContent=demo?'Three bowl labels ready':files.length===1?files[0].name:files.length?files.length+' drafts selected':'Drop drafts here or choose files'
    $('note').textContent=''
    $('draft').value=''
  }
  $('draft').onchange=e=>choose(e.target.files)
  $('sample').onclick=()=>choose([],true)
  $('clear').onclick=()=>choose()
  $('back').onclick=()=>{$('desk').hidden=false;$('results').hidden=true;$('action').focus();window.scrollTo(0,0)}
  $('drop').ondragover=e=>{e.preventDefault();$('drop').classList.add('over')}
  $('drop').ondragleave=()=>$('drop').classList.remove('over')
  $('drop').ondrop=e=>{e.preventDefault();$('drop').classList.remove('over');choose(e.dataTransfer.files)}
  $('measure').onsubmit=async e=>{
    e.preventDefault()
    const body=new FormData(e.target)
    if(!sample&&!files.length){$('note').textContent='Choose drafts or load the sample labels.';return}
    if(!body.has('show')){$('note').textContent='Select at least one analysis.';return}
    if(sample)body.set('example','bowl')
    for(const f of files)body.append('draft',f)
    $('action').disabled=true
    $('note').textContent='Checking the collection…'
    try {
      let data=await api('/analyse',{method:'POST',body})
      for(let i=0;!data.done;i++) {
        if(i===40) throw Error('Still waiting. Try these files again shortly.')
        $('note').textContent='Reading '+data.pending+' distinct draft(s)…'
        await new Promise(ok=>setTimeout(ok,Math.min(350+i*180,3000)))
        data=await api('/jobs/'+data.ticket)
      }
      display(data)
      $('note').textContent=''
    } catch(error) {$('note').textContent=error.message}
    finally {$('action').disabled=false}
  }
}
if($('publish'))$('publish').onclick=async()=>{
  $('publish').disabled=true
  $('note').textContent='Publishing the next edition…'
  try {
    await api('/publish',{method:'POST',headers:{'X-Vellum':'edition'}})
    location.reload()
  } catch(error) {$('note').textContent=error.message;$('publish').disabled=false}
}
