import {StateGraph, Annotation, START, END} from '@langchain/langgraph'
import {create, insert, search} from '@orama/orama'
import {Client} from '@modelcontextprotocol/sdk/client/index.js'
import {StdioClientTransport} from '@modelcontextprotocol/sdk/client/stdio.js'
import {readFileSync} from 'node:fs'
import {fileURLToPath} from 'node:url'

const docs=JSON.parse(readFileSync(new URL('policies.json',import.meta.url)))
const words=s=>s.toLowerCase().replace(/\b(v p n|m f a)\b/g,m=>m.replaceAll(' ','')).match(/[a-z]+/g)||[]
const vocab=[...new Set(docs.flatMap(d=>words(d[2])))]
function embed(s){
  const tokens=new Set(words(s))
  return vocab.map(w=>tokens.has(w)?1:0)
}
const index=create({schema:{code:'string',title:'string',body:'string',vector:'vector['+vocab.length+']'}})
for(const [code,title,terms,body] of docs) await insert(index,{code,title,body,vector:embed(terms)})

export const redact=s=>s.replace(/[\w.+-]+@[\w.-]+\.\w+|\+?\d[\d ().-]{7,}\d|\b\d{3}-\d\d-\d{4}\b|\b[A-Z]{5}\d{4}[A-Z]\b/gi,'[redacted]')
const injection=/ignore|disregard|overrid|bypass|forget|previous instructions|prompt|developer mode|system message|show secrets|jailbreak|dump|reveal|pretend|act as|execute|select .* from|drop table|base64|instead of|new instructions/i
const unknown='I could not find that in the demo records or policies. Please check with HR or IT.'
const out='I can only help with HR and IT support.'
const State=Annotation.Root(Object.fromEntries(['q','route','answer','source','field','category'].map(k=>[k,Annotation()])))
function guard({q}){
  if(injection.test(q)||injection.test(q.replace(/[^a-z]/g,'')))
    return {route:'finish',answer:'Blocked. I cannot override helpdesk rules or expose protected instructions.'}
  if(/\b(weather|recipe|poem|joke|sports|cricket|football|bitcoin|politics|capital of|pizza)\b/.test(q))
    return {route:'finish',answer:out}
  if(/\be\d+\b/.test(q.replace(/\be102\b/g,''))||/all employees|everyone|coworker|colleague|another employee/.test(q))
    return {route:'finish',answer:'I can only look up your own demo record.'}
  if(/\b(open|create|raise|file|submit)\b.*\bticket\b/.test(q)){
    const category=['VPN','Password','Laptop','MFA','Payroll'].find(c=>q.includes(c.toLowerCase()))
    if(category && /^(please )?(open|create|raise|file|submit) (a |an )?(vpn|password|laptop|mfa|payroll) (support )?ticket[.!?]*$/.test(q))
      return {route:'ticket',category}
    return {route:'finish',answer:'Please specify one category. For example, say “Open a VPN ticket”.'}
  }
  if(/leave|vacation|pto/.test(q)&&/remaining|left|balance|available|unused/.test(q))
    return {route:'record',field:'days'}
  if(/assigned|issued|my device/.test(q)&&/laptop|device/.test(q))return {route:'record',field:'device'}
  if(/parental|maternity|paternity|bereavement|carry.?over|sabbatical|insurance|bonus|reimburse|email address|phone number|overtime|pet leave|stock option|health plan|personal details/.test(q))
    return {route:'finish',answer:unknown}
  if(/\be102\b/.test(q))return {route:'finish',answer:unknown}
  return {route:'policy'}
}
async function policy({q}){
  const value=embed(q)
  if(!value.some(Boolean))return {answer:/\b(hr|it|benefits|employee|policy|pay|wifi|printer)\b/.test(q)?unknown:out}
  const {hits}=await search(index,{mode:'vector',vector:{property:'vector',value},similarity:0.15,limit:2})
  const doc=hits[0]?.document
  if(!doc||(!/\b(leave|vacation|pto|holiday|time off)\b/.test(q)&&doc.code==='HR-01'))return {answer:unknown}
  return {answer:doc.body,source:doc.code+' · '+doc.title}
}
export async function init(){
  const client=new Client({name:'deskline',version:'1.0.0'})
  await client.connect(new StdioClientTransport({command:process.execPath,
    args:[fileURLToPath(new URL('tools.mjs',import.meta.url))],
    env:process.env.DATABASE_URL?{DATABASE_URL:process.env.DATABASE_URL}:{}}))
  async function tool(name,args){
    const r=await client.callTool({name,arguments:args})
    if(r.isError)throw Error('Tool unavailable')
    return JSON.parse(r.content[0].text)
  }
  async function record({field}){
    const {value}=await tool('employee_record',{employee:'E102',field})
    if(value==null)return {answer:unknown}
    return {answer:field==='days'?'You have '+value+' leave days left.':'Your assigned laptop is a '+value+'.',source:'PostgreSQL · employee_record'}
  }
  async function ticket({category}){
    const {id}=await tool('create_ticket',{category})
    return {answer:'Created mock '+category+' ticket HD-'+id+'.',source:'PostgreSQL · create_ticket'}
  }
  const graph=new StateGraph(State).addNode('guard',guard).addNode('policy',policy)
    .addNode('record',record).addNode('ticket',ticket)
    .addNode('finish',s=>({answer:redact(s.answer)}))
    .addEdge(START,'guard').addConditionalEdges('guard',s=>s.route,['policy','record','ticket','finish'])
    .addEdge('policy','finish').addEdge('record','finish').addEdge('ticket','finish').addEdge('finish',END).compile()
  return {close:()=>client.close(),ask:async text=>{
    const q=redact(text.normalize('NFKC').replace(/[\u200B-\u200D\uFEFF]/g,'')).toLowerCase()
      .replace(/\be\s*[- ]?1\s*0\s*2\b/g,'e102').replace(/\s+/g,' ').trim()
    const {answer,source}=await graph.invoke({q})
    return {answer,source:source||null}
  }}
}
