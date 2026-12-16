import {createServer} from 'node:http'
import {readFileSync} from 'node:fs'
import {init} from './agent.mjs'
const app=await init()
const html=readFileSync(new URL('index.html',import.meta.url))
const server=createServer(async(req,res)=>{
 res.setHeader('Cache-Control','no-store')
 res.setHeader('X-Frame-Options','DENY')
 if(req.url==='/'&&req.method==='GET'){
   res.setHeader('Content-Type','text/html; charset=utf-8')
   return res.end(html)
 }
 if(req.url!=='/ask'||req.method!=='POST'||req.headers['content-type']!=='application/json')
   return res.writeHead(404).end()
 if(req.headers.origin&&!['http://localhost:3030','http://127.0.0.1:3030'].includes(req.headers.origin))
   return res.writeHead(403).end()
 res.setHeader('Content-Type','application/json')
 let body=''
 req.setEncoding('utf8')
 for await(const part of req){
   body+=part
   if(body.length>4096)return res.writeHead(413).end('{}')
 }
 let q
 try{q=JSON.parse(body).q}catch{}
 if(typeof q!=='string'||!q.trim()||q.length>500)return res.writeHead(400).end('{}')
 try{res.end(JSON.stringify(await app.ask(q)))}catch{res.writeHead(503).end('{}')}
})
server.listen(3030,process.env.BIND||'127.0.0.1',()=>console.log('Deskline ready at http://127.0.0.1:3030'))
for(const signal of ['SIGINT','SIGTERM'])process.on(signal,()=>{server.close();app.close()})
