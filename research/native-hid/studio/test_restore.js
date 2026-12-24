// Offline only. Pass a local Firmware directory and the GameSir Connect install folder.
// Only reads package and DLL bytes. The VM has no real hardware or process APIs.
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const [root, app, archive] = process.argv.slice(2);
const tools = path.resolve(__dirname, '../tools');
const code = fs.readFileSync(path.join(tools, 'flash_firmware.js'), 'utf8');
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const id = hash('mock-device');
let passed = 0;
for (const [component, model, old, newer, dual] of [
  ['controller','DV','2.29','2.42',1], ['receiver','DG','1.35','1.42',0],
]) {
  const target = 'GS_G7_Pro_CE_' + model;
  const archived = newer[0]+'.39';
  for (const version of [old, newer, ...(archive ? [archived] : [])]) {
    const folder = version === archived ? archive : version === old ? root : path.join(root, 'UNTESTED');
    const file = path.join(folder, target + '_V' + version.replace('.', '') + '_Key.ufw');
    const args = version === archived ? ['--stock', '--archived'] : version === old ? ['--stock'] : ['--stock', '--candidate'];
    const original = fs.readFileSync(file);
    const patchFile = version !== newer ? path.join(root,component+'-native-4k.ufw')
      : file.replace('.ufw','-native-4k-UNTESTED.ufw');
    const patched = fs.readFileSync(patchFile);
    for (const from of [old, newer]) {
      const source = from.replace('.','').split('').join('.');
      const inspect = [...args, '--inspect'];
      const write = [...args, '--from-version',source,'--expect-device',id,'--write'];
      function simulate(options, bad={}, expected=1, writes=0) {
        let calls=0, queries=0, mode, recovery=0, loaded, error='', receipt;
        const stock = options.includes('--stock');
        const image = stock ? original : patched;
        const proc = {platform:'win32', arch:'ia32', execPath:path.join(app,'GameSir Connect.exe'), exitCode:0,
          argv:['runtime','helper',component,'H',stock?file:patchFile,bad.path?'wrong':file,...options]};
        const dll = {
          JL_loadUfwData: buf => { loaded=buf; return bad.load || 0; },
          JL_getUfwPidVid: (t,l,v) => {t.write(target);v.write(bad.version||version);return 0;},
          JL_getUfwCrc: () => bad.crc || 0,
          JL_queryDevicePidVid: (d,t,l,v) => {
            queries++;t.write(bad.model||target);v.write(bad.swap && queries>1?'9.99':bad.source||from);
            return bad.reject || 0;
          },
          JL_queryDeviceDesc: (d,b) => {b.write(bad.desc||'BR27UBOOT1.00');return bad.descError||0;},
          JL_setDualBackupBurning: n => {mode=n;return bad.mode||0;},
          JL_upgradeDevice: () => {calls++;return bad.failure||0;},
        };
        const modules = {
          fs:{readFileSync:(f,...a)=>bad.patch && f===file ? patched :
            bad.wrongImage && f===patchFile ? original : fs.readFileSync(f,...a),writeSync:()=>{}},
          path,crypto,'ffi-napi':{Library:()=>dll},'ref-napi':{alloc:()=>null},
          child_process:{execFileSync:()=>++recovery>1 && bad.change?'different':'mock-device'},
        };
        vm.runInNewContext(code, {Buffer, process:proc,__dirname:tools,require:n=>modules[path.basename(n)],
          console:{error:msg=>error=msg,log:msg=>{if(msg.startsWith('PANDA_CHECK ')) receipt=JSON.parse(msg.slice(12));}}});
        assert.equal(proc.exitCode,expected,error);
        assert.equal(calls,writes);
        if (!expected || calls) assert.deepEqual(loaded,image);
        if (!expected && !calls) {
          assert.equal(receipt.image,hash(image));
          assert.equal(receipt.stock,stock);
          assert.equal(receipt.installed,bad.source || from);
          assert.equal(receipt.version,version);
          assert.equal(mode,undefined);
        }
        if (calls) {
          assert.equal(queries,2);assert.equal(recovery,2);assert.equal(mode,dual);
        }
        passed++;
      }
      simulate(inspect,{},0);
      simulate(write,{},0,1);
      simulate([...args,'--write']);
      simulate([...args,'--from-version',source,'--write']);
      simulate([...args,'--queue3','--inspect']);
      simulate([...args,'--rollback-from',source,'--write']);
      for (const bad of [{path:true},{patch:true},{source:'9.99'},{model:'OTHER'},{version:'9.99'},
                         {load:-1},{crc:2},{reject:-3},{descError:1},{desc:'other'}]) {
        simulate(inspect,bad);simulate(write,bad);
      }
      for (const bad of [{mode:1},{change:true},{swap:true}]) simulate(write,bad);
      simulate(write,{failure:5},1,1);
      if (version === archived) {
        simulate(['--archived','--inspect']);
        simulate([...args,'--candidate','--inspect']);
        simulate(['--stock','--inspect']);
        simulate(['--stock','--candidate','--inspect']);
        simulate(inspect,{source:archived});
        simulate(write,{source:archived});
      }
      if (version !== newer) continue;
      const test = ['--candidate', '--inspect'];
      const upgrade = (v, allow=true) => ['--candidate','--from-version',v.replace('.','').split('').join('.'),
        ...(allow ? ['--allow-untested'] : []),'--expect-device',id,'--write'];
      simulate(test,{},0);
      simulate(upgrade(from,false),{},0,1);
      simulate(upgrade(from));
      simulate(['--candidate','--allow-untested','--inspect']);
      if (from !== old) continue;
      for (const v of ['0.01','0.99','1.00',newer[0]+'.41']) {
        simulate(test,{source:v},0);
        simulate(upgrade(v),{source:v},0,1);
        simulate(upgrade(v,false),{source:v});
        simulate(inspect,{source:v});
        simulate(['--stock',...upgrade(v)],{source:v});
        if (component==='receiver') {
          simulate(['--candidate','--queue3','--inspect'],{source:v});
        }
      }
      for (const v of ['0.00','x.xx','1.2x','1.2',newer[0]+'.43','3.00','9.99']) {
        simulate(test,{source:v});
        simulate(upgrade(v),{source:v});
      }
      const v = newer[0]+'.37';
      for (const bad of [{model:'OTHER'},{model:'GS_G7_Pro_CE_'+(model==='DV'?'DG':'DV')},
                         {desc:'other'},{wrongImage:true},{patch:true},{crc:1},{reject:2},{descError:3}]) {
        simulate(test,{source:v,...bad});
        simulate(upgrade(v),{source:v,...bad});
      }
      for (const bad of [{source:newer[0]+'.38'},{mode:1},{swap:true},{change:true}]) {
        simulate(upgrade(v),{source:v,...bad});
      }
    }
  }
}
console.log(passed+' offline stock restoration and Standard upgrade cases passed');
