/* GLB from a saved page. Run offline with Node. Never evaluates page code. */
'use strict'
const fs=require('node:fs'),crypto=require('node:crypto'),zlib=require('node:zlib')
const form=require('./die6.js')
const [input,output]=process.argv.slice(2)
const html=fs.readFileSync(input,'utf8')
const q=html.match(/<script id="plate" type="application\/json">(.+?)<\/script>/)
if(!q)throw Error('Missing data')
const {info,maps,relief}=JSON.parse(q[1])
const bin=s=>Buffer.from(s,'base64')
const parts=form.mesh(info,zlib.inflateSync(bin(relief)))
const file=form.glb(info,parts,maps.map(bin))
const report={sha256:crypto.createHash('sha256').update(file).digest('hex'),bytes:file.length,
  vertices:parts.reduce((a,b)=>a+b.p.length/3,0),triangles:parts.reduce((a,b)=>a+b.i.length/3,0)}
if(output)fs.writeFileSync(output,file,{flag:'wx'})
console.log(JSON.stringify(report))
