export const TOKEN_KEY = 'orvin.guardian.session.v2';
export async function api(path: string, body?: unknown, method?: string): Promise<any> {
  const token = localStorage.getItem(TOKEN_KEY);
  const res = await fetch('/api' + path, {method:method || (body === undefined ? 'GET' : 'POST'), headers:{'Content-Type':'application/json', ...(token ? {Authorization:`Bearer ${token}`} : {})}, ...(body === undefined ? {} : {body:JSON.stringify(body)})});
  const data = await res.json().catch(() => ({detail:'Unexpected server response.'}));
  if(!res.ok) {const detail = Array.isArray(data.detail) ? data.detail.map((x:any)=>x.msg).join('; ') : data.detail; throw new Error(detail || `Request failed (${res.status})`);}
  return data;
}
export function download(data: unknown, name: string, type='application/json') {
  const u=URL.createObjectURL(new Blob([typeof data==='string'?data:JSON.stringify(data,null,2)],{type}));
  const a=document.createElement('a');a.href=u;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(u),1000);
}
export function ago(value:string) {
  const n=Math.max(0,(Date.now()-new Date(value).getTime())/1000);
  return n<60?'Just now':n<3600?`${Math.floor(n/60)}m ago`:n<86400?`${Math.floor(n/3600)}h ago`:new Date(value).toLocaleDateString();
}
