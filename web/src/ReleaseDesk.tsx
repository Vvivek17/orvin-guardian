import React from 'react';
import {ArrowRight, CheckCircle2, Circle, Download, FileCode2, FlaskConical, GitBranch, Layers3, ShieldCheck} from 'lucide-react';
import './release-desk.css';

export function ChangeIntelligence({run}:{run:any}) {
  const ci=run.change_intelligence;
  if(!ci)return null;
  return <section className="intelligence-strip" aria-label="Change intelligence">
    <div className="intelligence-heading"><div><Layers3 size={17}/><b>Change intelligence</b></div><span>Code {ci.base_index} <b>{ci.memory_adjustment>=0?'+':''}{ci.memory_adjustment}</b> memory = {ci.final_index} priority</span></div>
    <div className="lens-grid">{ci.lenses.map((l:any)=><div className={l.finding_count?'lens active':'lens'} key={l.category}><span>{l.title}</span><strong>{l.finding_count}</strong><small>{l.finding_count?`Peak weight ${l.peak_weight}`:'No supported pattern'}</small></div>)}</div>
    <p>{ci.notice}</p>
  </section>;
}

type Props={data:any;comparison:any;busy:boolean;onNavigate:(page:'studio'|'memory'|'lab'|'activity')=>void;onConnections:()=>void;onSeed:()=>void;onScenario:(id:string)=>void;onOpen:(run:any)=>void;onReport:(id:string)=>void};
export default function ReleaseDesk({data,comparison,busy,onNavigate,onConnections,onSeed,onScenario,onOpen,onReport}:Props) {
  const incidents=data.incidents||[];
  const runs=data.runs||[];
  const active=incidents.filter((m:any)=>m.status==='active');
  const confirmed=incidents.filter((m:any)=>m.sync?.status==='confirmed');
  const checked=runs.find((r:any)=>r.validation?.status==='focused_checks_passed');
  const latest=runs[0];
  const steps=[
    {title:'Retain experience',done:incidents.length>0,text:`${incidents.length} local lessons. Synthetic examples stay labeled.`,action:incidents.length?'Inspect memory':'Load examples',click:incidents.length?()=>onNavigate('memory'):onSeed},
    {title:'Confirm cloud recall',done:confirmed.length>0,text:`${confirmed.length} lessons observed in actual cloud recall. Configuration alone is not proof.`,action:'Verify in library',click:()=>onNavigate('memory')},
    {title:'Compare identical inputs',done:!!comparison,text:comparison?`Observed memory adjustment: ${comparison.changes.risk_delta} points. Both arms share one diff hash.`:'Run the same input and policy with memory off and on. No scripted Day 1 score.',action:'Open learning lab',click:()=>onNavigate('lab')},
    {title:'Check the bounded remedy',done:!!checked,text:checked?`Observed exits ${checked.validation.baseline.exit_code} → ${checked.validation.patched.exit_code}; patch applied: ${checked.validation.patch_applied}.`:'Execute only a bundled trusted fixture. Record real output before claiming a check passed.',action:checked?'Inspect checked review':'Open review studio',click:checked?()=>onOpen(checked):()=>onNavigate('studio')},
  ];
  return <>
    <div className="page-heading"><div><div className="eyebrow">A DEMO GROUNDED IN OBSERVED STATE</div><h1>Release desk<span className="heading-dot">.</span></h1><p>Experience → evidence → a bounded guard → the next lesson.</p></div><button className="btn secondary" onClick={onConnections}>Check connections <ArrowRight size={15}/></button></div>
    <section className="release-hero"><div><div className="section-kicker"><GitBranch size={17}/> LIVE WALKTHROUGH</div><h2>Tell the story.<br/>Keep the proof.</h2><p>Each step below reflects this workspace—not invented elapsed days, canned risk percentages, or an unrun “safe” patch.</p></div><div className="release-progress"><ShieldCheck size={34}/><strong>{steps.filter(s=>s.done).length}<span> / 4</span></strong><span>observed demo milestones</span></div></section>
    <div className="walkthrough-grid">{steps.map((s,i)=><section className={'panel walkthrough-step'+(s.done?' observed':'')} key={s.title}><div className="walkthrough-number"><span>0{i+1}</span>{s.done?<CheckCircle2 size={18}/>:<Circle size={18}/>}</div><h3>{s.title}</h3><p>{s.text}</p><button className="text-link" disabled={busy} onClick={s.click}>{s.action} <ArrowRight size={14}/></button></section>)}</div>
    <div className="release-columns"><section className="panel scenario-catalog"><div className="panel-heading"><div><div className="section-kicker"><FlaskConical size={16}/> CHALLENGE THE BOUNDARIES</div><h3>Scenario workbench</h3></div><span className="badge purple">{data.scenarios.length} changes</span></div><p>These are synthetic input examples. Selecting one never substitutes a preset score or overwrites a pasted review behind the scenes.</p><div className="catalog-grid">{data.scenarios.map((s:any)=><button key={s.id} disabled={busy} onClick={()=>onScenario(s.id)}><FileCode2 size={17}/><span><b>{s.title}</b><small>{s.subtitle}</small></span><ArrowRight size={14}/></button>)}</div></section>
    <section className="panel policy-inventory"><div className="section-kicker"><Layers3 size={16}/> SCOPED POLICY INVENTORY</div><h3>{active.length} active experiences</h3><p>A local ledger inventory—not an AI reflection or proof of cloud ingestion. Retired and superseded lessons are excluded from this list.</p>{active.slice(0,5).map((m:any)=><div className="inventory-rule" key={m.id}><b>{m.title}</b><span>{m.service} · {m.environment} {m.synthetic?'· synthetic':''}</span><p>{m.prevention}</p></div>)}{!active.length&&<button className="btn secondary" disabled={busy} onClick={onSeed}>Load labeled examples</button>}<button className="text-link" onClick={()=>onNavigate('memory')}>Inspect provenance and failed fixes <ArrowRight size={14}/></button></section></div>
    {latest&&<section className="panel release-latest"><div className="panel-heading"><div><div className="section-kicker">LATEST PERSISTED REVIEW</div><h3>{latest.title}</h3><p>{latest.service} · {latest.environment} · {latest.memory_source} memory</p></div><span className={'badge '+(latest.release_gate?.status==='hold'?'red':'purple')}>{latest.release_gate?.status?.replaceAll('_',' ')||latest.decision}</span></div><ChangeIntelligence run={latest}/><div className="release-actions"><button className="btn secondary" disabled={busy} onClick={()=>onOpen(latest)}>Inspect full review <ArrowRight size={14}/></button><button className="btn primary" disabled={busy} onClick={()=>onReport(latest.id)}><Download size={14}/> Export PR report</button></div></section>}
    <div className="alert info"><ShieldCheck size={18}/><span>A CI disposition is a focused review signal, not an installed merge gate. The included preflight client returns explicit exit codes; PR posting and branch-protection setup remain your choice. No arbitrary repository code is executed.</span></div>
  </>;
}
