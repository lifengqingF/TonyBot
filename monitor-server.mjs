import {createServer} from 'node:http';
import {readFile,writeFile,mkdir} from 'node:fs/promises';
import {randomUUID} from 'node:crypto';
import {extname} from 'node:path';

const root=new URL('./dist/',import.meta.url);
const recordings=new URL('./runs/monitor/',import.meta.url);
const host='127.0.0.1:8765';
const types={'.html':'text/html; charset=utf-8','.css':'text/css','.mjs':'text/javascript',
  '.js':'text/javascript','.wasm':'application/wasm','.json':'application/json'};
const server=createServer(async(req,res)=>{
  const fail=code=>res.writeHead(code).end();
  if(req.headers.host!==host)return fail(403);
  try{
    if(req.method==='POST' && req.url==='/capture'){
      if(req.headers.origin!=='http://'+host || req.headers['x-tonybot']!=='monitor')return fail(403);
      const length=Number(req.headers['content-length']);
      if(!Number.isSafeInteger(length)||length<4||length>67108864)return fail(413);
      const chunks=[];
      for await(const chunk of req)chunks.push(chunk);
      const bytes=Buffer.concat(chunks);
      if(bytes.readUInt32BE(0)!==0x1a45dfa3)return fail(415);
      const file='bench-'+randomUUID()+'.webm';
      await mkdir(recordings,{recursive:true});
      await writeFile(new URL(file,recordings),bytes,{flag:'wx'});
      console.log('Saved runs/monitor/'+file);
      res.writeHead(201,{'Content-Type':'text/plain'}).end(file);
      return;
    }
    if(req.method!=='GET')return fail(405);
    const path=req.url.split('?')[0];
    const name=path==='/'?'monitor.html':path.slice(1);
    if(!/^(vendor\/)?[a-zA-Z0-9_-]+\.[a-z0-9]+$/.test(name))return fail(404);
    const bytes=await readFile(new URL(name,root));
    res.writeHead(200,{'Content-Type':types[extname(name)]||'application/octet-stream',
      'Cache-Control':'no-store','Cross-Origin-Resource-Policy':'same-origin',
      'X-Frame-Options':'DENY'}).end(bytes);
  }catch(err){fail(err.code==='ENOENT'?404:500)}
});
server.listen(8765,'127.0.0.1',()=>console.log('http://'+host+'/monitor.html'));
