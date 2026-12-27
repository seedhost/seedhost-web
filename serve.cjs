// Local stand-in for the web host: serves dist/ with the same rules as its .htaccess
// (clean URLs, .html and trailing-slash redirects, folder slash, 404 page, byte ranges for video, cache headers).
// node serve.cjs [port]  -> prints the base URL
const http=require('node:http'),fs=require('node:fs'),path=require('node:path');
const dist=path.join(__dirname,'dist'),port=+(process.argv[2]||0);
const TYPES={'.html':'text/html; charset=utf-8','.css':'text/css','.webp':'image/webp','.avif':'image/avif','.js':'text/javascript','.json':'application/json','.png':'image/png','.woff2':'font/woff2','.mp4':'video/mp4','.txt':'text/plain; charset=utf-8','.xml':'application/xml; charset=utf-8','.ico':'image/x-icon','.svg':'image/svg+xml'};
const isFile=f=>f.startsWith(dist)&&fs.existsSync(f)&&fs.statSync(f).isFile(),isDir=f=>f.startsWith(dist)&&fs.existsSync(f)&&fs.statSync(f).isDirectory();
const server=http.createServer((req,res)=>{
 const url=new URL(req.url,'http://x'),p=decodeURIComponent(url.pathname),go=to=>res.writeHead(301,{Location:to+url.search}).end();
 let m;
 if((m=/^\/(.*\/)?index\.html$/.exec(p)))return go('/'+(m[1]||''));
 if((m=/^\/(.+)\.html$/.exec(p))&&m[1]!=='404')return go('/'+m[1]);
 const disk=path.join(dist,p);
 if(/^\/assets\/seed\.[0-9a-f]{10}\.png$/.test(p)&&!isFile(disk))return go('/favicon.png');
 if(p.length>1&&p.endsWith('/')&&!isDir(disk))return go(p.slice(0,-1));
 if(!p.endsWith('/')&&isDir(disk))return go(p+'/');
 let file=isFile(disk)?disk:isDir(disk)?path.join(disk,'index.html'):disk+'.html',status=200;
 if(!isFile(file)||path.basename(file).startsWith('.')){file=path.join(dist,'404.html');status=404}
 const size=fs.statSync(file).size,ext=path.extname(file),headers={'Content-Type':TYPES[ext]||'application/octet-stream','Accept-Ranges':'bytes',
  'Cache-Control':/\.[0-9a-f]{10}\.[a-z0-9]+$/.test(file)?'public, max-age=31536000, immutable':'no-cache'};
 const range=/bytes=(\d*)-(\d*)/.exec(req.headers.range||'');
 if(range&&status===200){const start=range[1]?+range[1]:size-+range[2],end=range[1]&&range[2]?Math.min(+range[2],size-1):size-1;
  res.writeHead(206,{...headers,'Content-Range':`bytes ${start}-${end}/${size}`,'Content-Length':end-start+1});return fs.createReadStream(file,{start,end}).pipe(res)}
 res.writeHead(status,{...headers,'Content-Length':size});if(req.method==='HEAD')return res.end();fs.createReadStream(file).pipe(res);
});
server.listen(port,'127.0.0.1',()=>console.log('http://127.0.0.1:'+server.address().port));
