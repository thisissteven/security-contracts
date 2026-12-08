/**
 * @license
 * Copyright 2025 Qwen Code
 
* SPDX-License-Identifier: Apache-2.0
 */

im
port { describe, it, expect, beforeEach, afte
rEach, vi } from 'vitest';
import * as fs fro
m 'node:fs/promises';
import { join } from 'n
ode:path';
import { tmpdir } from 'node:os';


// Make node:fs/promises spy-able for failur
e injection; all functions keep
// their real
 implementations unless a test spies on them.

vi.mock('node:fs/promises', async (importOri
ginal) => ({
  ...(await importOriginal<typeo
f import('node:fs/promises')>()),
}));

const
 mockStorageDir = vi.hoisted(() => vi.fn());

vi.mock('../config/storage.js', () => ({
  St
orage: { getGlobalQwenDir: mockStorageDir },

}));

vi.mock('../utils/debugLogger.js', () =
> ({
  createDebugLogger: () => ({
    debug:
 vi.fn(),
    warn: vi.fn(),
    error: vi.fn
(),
  }),
}));

import {
  FileHistoryService
,
  serializeSnapshot,
  deserializeSnapshots
,
} from './fileHistoryService.js';
import { 
arePermissionBitsEnforced } from '../test-uti
ls/permission-bits.js';

describe('atomic bac
kup publication', () => {
  let projectDir: s
tring;
  let storageDir: string;
  let backup
Dir: string;
  let service: FileHistoryServic
e;

  beforeEach(async () => {
    projectDir
 = await fs.mkdtemp(join(tmpdir(), 'fh-atomic
-project-'));
    storageDir = await fs.mkdte
mp(join(tmpdir(), 'fh-atomic-storage-'));
   
 backupDir = join(storageDir, 'file-history',
 'test-session');
    // Pre-create so inject
ed copyFile failures are plain Errors, not
  
  // ENOENTs that safeCopyFile would retry vi
a its mkdir branch.
    await fs.mkdir(backup
Dir, { recursive: true });
    mockStorageDir
.mockReturnValue(storageDir);
    service = n
ew FileHistoryService('test-session', true, p
rojectDir);
  });

  afterEach(async () => {

    vi.restoreAllMocks();
    await fs.rm(pro
jectDir, { recursive: true, force: true });
 
   await fs.rm(storageDir, { recursive: true,
 force: true });
  });

  const primeTracked 
= async (content: string) => {
    const file
 = join(projectDir, 'a.txt');
    await fs.wr
iteFile(file, content);
    await service.mak
eSnapshot('p1');
    return file;
  };

  con
st injectCaptureFailure = (phase: 'copyFile' 
| 'chmod' | 'rename') => {
    if (phase === 
'copyFile') {
      // Simulate a crash mid-c
opy: some bytes landed, then the operation
  
    // died.
      vi.spyOn(fs, 'copyFile').m
ockImplementationOnce(async (_src, target) =>
 {
        await fs.writeFile(target as strin
g, 'partial');
        throw new Error('simul
ated crash mid-copyFile');
      });
    } el
se {
      vi.spyOn(fs, phase).mockRejectedVa
lueOnce(
        new Error(`simulated ${phase
} failure`),
      );
    }
  };

  it.each([
'copyFile', 'chmod', 'rename'] as const)(
   
 'does not publish incomplete contents when %
s fails during trackEdit',
    async (phase) 
=> {
      const file = await primeTracked('o
riginal-content');
      injectCaptureFailure
(phase);
      await service.trackEdit(file);


      // trackEdit swallows capture failure
s and records nothing.
      expect(
        
service.getSnapshots()[0].trackedFileBackups[
'a.txt'],
      ).toBeUndefined();
      // N
o final blob and no temporary leftover.
     
 expect(await fs.readdir(backupDir)).toEqual(
[]);
      expect(await fs.readFile(file, 'ut
f8')).toBe('original-content');
    },
  );


  it.each(['copyFile', 'chmod', 'rename'] as 
const)(
    'surfaces a failed %s capture thr
ough the failed flag and filesFailed',
    as
ync (phase) => {
      const file = await pri
meTracked('original-content');
      await se
rvice.trackEdit(file);
      const v1Name =
 
       service.getSnapshots()[0].trackedFileB
ackups['a.txt']!.backupFileName!;
      await
 fs.writeFile(file, 'edited-content');

     
 injectCaptureFailure(phase);
      await ser
vice.makeSnapshot('p2');

      const entry =
 service.getSnapshots()[1].trackedFileBackups
['a.txt']!;
      expect(entry.failed).toBe(t
rue);
      // Only the confirmed v1 blob rem
ains; nothing incomplete published.
      exp
ect(await fs.readdir(backupDir)).toEqual([v1N
ame]);

      const result = await service.re
wind('p2');
      expect(result.filesFailed).
toEqual([file]);
      expect(await fs.readFi
le(file, 'utf8')).toBe('edited-content');
   
 },
  );

  it('retries a transient EPERM ren
ame and publishes the complete backup', async
 () => {
    const file = await primeTracked(
'original-content');
    vi.spyOn(fs, 'rename
').mockImplementationOnce(async () => {
     
 throw Object.assign(new Error('transient loc
k'), { code: 'EPERM' });
    });
    await se
rvice.trackEdit(file);

    const entry = ser
vice.getSnapshots()[0].trackedFileBackups['a.
txt']!;
    expect(entry.failed).toBeUndefine
d();
    expect(entry.backupFileName).toEqual
(expect.any(String));
    expect(await fs.rea
ddir(backupDir)).toEqual([entry.backupFileNam
e]);
    expect(
      await fs.readFile(join
(backupDir, entry.backupFileName!), 'utf8'),

    ).toBe('original-content');
  });

  it('
surfaces a persistent EPERM rename as a faile
d capture after retries exhaust', async () =>
 {
    const file = await primeTracked('origi
nal-content');
    vi.spyOn(fs, 'rename').moc
kImplementation(async () => {
      throw Obj
ect.assign(new Error('persistent lock'), { co
de: 'EPERM' });
    });
    await service.tra
ckEdit(file);

    expect(
      service.getS
napshots()[0].trackedFileBackups['a.txt'],
  
  ).toBeUndefined();
    expect(await fs.read
dir(backupDir)).toEqual([]);
  });

  /**
   
* The confirmed crash window from issue #1689
6: two concurrent trackEdit
   * calls target
 the same deterministic hash@v1 path (trackEd
it's own
   * comment acknowledges this). The
 first copy completes and its snapshot
   * e
ntry is confirmed; the second copy is interru
pted mid-write. The
   * interrupted copy mus
t land on its own temporary file, never trunc
ate
   * the blob the confirmed entry already
 references.
   */
  const raceCaptureWithCra
sh = async (file: string) => {
    const real
CopyFile = fs.copyFile;
    let calls = 0;
  
  let signalSecond!: () => void;
    let rele
aseSecond!: () => void;
    const secondStart
ed = new Promise<void>((r) => (signalSecond =
 r));
    const secondReleased = new Promise<
void>((r) => (releaseSecond = r));
    const 
spy = vi
      .spyOn(fs, 'copyFile')
      .
mockImplementation(async (src, dst, mode) => 
{
        calls += 1;
        if (calls === 1
) {
          await realCopyFile(src, dst, mo
de);
          return;
        }
        sign
alSecond();
        await secondReleased;
   
     await fs.writeFile(dst as string, 'parti
al');
        throw new Error('simulated cras
h mid-copyFile (concurrent overwrite)');
    
  });

    const first = service.trackEdit(fi
le);
    const second = service.trackEdit(fil
e);
    await secondStarted;
    // Let the s
uccessful capture record its confirmed entry 
before the
    // crash lands.
    await Prom
ise.race([first, second]);
    releaseSecond(
);
    await Promise.all([first, second]);
  
  spy.mockRestore();
  };

  it('a concurrent
 capture crash must not truncate the blob ref
erenced by a confirmed snapshot entry', async
 () => {
    const file = await primeTracked(
'original-content');
    await raceCaptureWit
hCrash(file);

    const entry = service.getS
napshots()[0].trackedFileBackups['a.txt']!;
 
   expect(entry.backupFileName).toEqual(expec
t.any(String));
    expect(entry.failed).toBe
Undefined();
    expect(
      await fs.readF
ile(join(backupDir, entry.backupFileName!), '
utf8'),
    ).toBe('original-content');
    e
xpect(await fs.readdir(backupDir)).toEqual([e
ntry.backupFileName]);
  });

  it('rewind af
ter a concurrent capture crash must not silen
tly restore truncated content', async () => {

    const file = await primeTracked('origina
l-content');
    await raceCaptureWithCrash(f
ile);

    // Simulate process restart: persi
st + reload the snapshot history.
    const p
ersisted = JSON.parse(
      JSON.stringify(s
ervice.getSnapshots().map(serializeSnapshot))
,
    );
    const resumed = new FileHistoryS
ervice('test-session', true, projectDir);
   
 resumed.restoreFromSnapshots(deserializeSnap
shots(persisted));
    await resumed.validate
RestoredSnapshots();
    expect(
      resume
d.getSnapshots()[0].trackedFileBackups['a.txt
']!.failed,
    ).toBeUndefined();

    await
 fs.writeFile(file, 'edited-after-crash');
  
  const result = await resumed.rewind('p1');

    expect(result.filesFailed).toEqual([]);
 
   expect(await fs.readFile(file, 'utf8')).to
Be('original-content');
  });

  it('preserve
s the previous complete checkpoint when a lat
er capture fails', async () => {
    const fi
le = await primeTracked('v1-content');
    aw
ait service.trackEdit(file);
    const v1Name
 =
      service.getSnapshots()[0].trackedFil
eBackups['a.txt']!.backupFileName!;
    await
 fs.writeFile(file, 'v2-content');

    vi.sp
yOn(fs, 'rename').mockRejectedValueOnce(
    
  new Error('simulated rename failure'),
    
);
    await service.makeSnapshot('p2');
    
expect(service.getSnapshots()[1].trackedFileB
ackups['a.txt']!.failed).toBe(
      true,
  
  );
    expect(await fs.readdir(backupDir)).
toEqual([v1Name]);
    expect(await fs.readFi
le(join(backupDir, v1Name), 'utf8')).toBe(
  
    'v1-content',
    );

    await fs.writeF
ile(file, 'v3-content');
    const result = a
wait service.rewind('p1');
    expect(result.
filesFailed).toEqual([]);
    expect(await fs
.readFile(file, 'utf8')).toBe('v1-content');

  });

  it('concurrent captures of the same 
file publish one complete backup without temp
orary leftovers', async () => {
    const fil
e = await primeTracked('original-content');
 
   await Promise.all([service.trackEdit(file)
, service.trackEdit(file)]);

    const entry
 = service.getSnapshots()[0].trackedFileBacku
ps['a.txt']!;
    expect(entry.failed).toBeUn
defined();
    expect(await fs.readdir(backup
Dir)).toEqual([entry.backupFileName]);
    ex
pect(
      await fs.readFile(join(backupDir,
 entry.backupFileName!), 'utf8'),
    ).toBe(
'original-content');
  });

  // Windows synt
hesizes st_mode from file attributes and chmo
d only toggles
  // the read-only bit, so per
mission assertions are meaningless there;
  /
/ guarded like sessionService.test.ts's forke
d-session mode sibling.
  it.runIf(process.pl
atform !== 'win32')(
    'publishes the backu
p with the source file permissions',
    asyn
c () => {
      const file = await primeTrack
ed('original-content');
      await fs.chmod(
file, 0o744);
      await service.trackEdit(f
ile);

      const entry = service.getSnapsho
ts()[0].trackedFileBackups['a.txt']!;
      c
onst backupStats = await fs.stat(join(backupD
ir, entry.backupFileName!));
      expect(bac
kupStats.mode & 0o777).toBe(0o744);
    },
  
);

  it('fsyncs the temporary file before th
e publication rename', async () => {
    cons
t file = await primeTracked('original-content
');
    const order: string[] = [];
    const
 openedPaths: string[] = [];
    const realOp
en = fs.open;
    const realRename = fs.renam
e;
    vi.spyOn(fs, 'open').mockImplementatio
n(async (path, flags, mode) => {
      opened
Paths.push(String(path));
      const handle 
= await realOpen(path, flags, mode);
      co
nst boundSync = handle.sync.bind(handle);
   
   handle.sync = async () => {
        order.
push('sync');
        return boundSync();
   
   };
      return handle;
    });
    vi.spy
On(fs, 'rename').mockImplementation(async (sr
c, dst) => {
      order.push('rename');
    
  return realRename(src, dst);
    });
    aw
ait service.trackEdit(file);

    expect(orde
r).toEqual(['sync', 'rename']);
    expect(op
enedPaths).toHaveLength(1);
    expect(opened
Paths[0]!.endsWith('.tmp')).toBe(true);
    c
onst entry = service.getSnapshots()[0].tracke
dFileBackups['a.txt']!;
    expect(entry.fail
ed).toBeUndefined();
    expect(await fs.read
dir(backupDir)).toEqual([entry.backupFileName
]);
  });

  // copyFile carries the source's
 mode onto the temporary; the flush must
  //
 still work when that mode is read-only, and 
the published blob must
  // keep the exact s
ource mode. Guarded by the kernel probe becau
se a
  // uid-0 runner ignores 0444 and would
 make the witness vacuous.
  it.runIf(arePerm
issionBitsEnforced())(
    'captures a read-o
nly source file and publishes its exact mode'
,
    async () => {
      const file = await 
primeTracked('original-content');
      await
 fs.chmod(file, 0o444);
      await service.t
rackEdit(file);

      const entry = service.
getSnapshots()[0].trackedFileBackups['a.txt']
!;
      expect(entry.failed).toBeUndefined()
;
      expect(entry.backupFileName).toEqual(
expect.any(String));
      const blob = join(
backupDir, entry.backupFileName!);
      expe
ct(await fs.readFile(blob, 'utf8')).toBe('ori
ginal-content');
      expect((await fs.stat(
blob)).mode & 0o777).toBe(0o444);
      expec
t(await fs.readdir(backupDir)).toEqual([entry
.backupFileName]);
    },
  );

  it('cleans 
up and closes the handle when the flush fails
', async () => {
    const file = await prime
Tracked('original-content');
    const realOp
en = fs.open;
    let closed = false;
    vi.
spyOn(fs, 'open').mockImplementation(async (p
ath, flags, mode) => {
      const handle = a
wait realOpen(path, flags, mode);
      handl
e.sync = async () => {
        throw new Erro
r('simulated fsync failure');
      };
      
const realClose = handle.close.bind(handle);

      handle.close = async () => {
        cl
osed = true;
        return realClose();
    
  };
      return handle;
    });

    await 
service.trackEdit(file);

    expect(
      s
ervice.getSnapshots()[0].trackedFileBackups['
a.txt'],
    ).toBeUndefined();
    expect(aw
ait fs.readdir(backupDir)).toEqual([]);
    e
xpect(closed).toBe(true);
  });

  it('concur
rent captures copy into distinct temporary fi
les', async () => {
    const file = await pr
imeTracked('original-content');
    const rea
lCopyFile = fs.copyFile;
    const destinatio
ns: string[] = [];
    let count = 0;
    let
 releaseBoth!: () => void;
    const bothStar
ted = new Promise<void>((r) => (releaseBoth =
 r));
    const spy = vi
      .spyOn(fs, 'co
pyFile')
      .mockImplementation(async (src
, dst, mode) => {
        destinations.push(d
st as string);
        count += 1;
        if
 (count === 2) releaseBoth();
        // Hold
 both copies until both have started, so a sh
ared temporary
        // name fails on every
 run instead of on an unlucky interleaving.
 
       await bothStarted;
        await realC
opyFile(src, dst, mode);
      });
    await 
Promise.all([service.trackEdit(file), service
.trackEdit(file)]);
    spy.mockRestore();

 
   expect(destinations).toHaveLength(2);
    
expect(destinations[0]).not.toBe(destinations
[1]);
    const entry = service.getSnapshots(
)[0].trackedFileBackups['a.txt']!;
    const 
finalPath = join(backupDir, entry.backupFileN
ame!);
    expect(destinations[0]).not.toBe(f
inalPath);
    expect(destinations[1]).not.to
Be(finalPath);
    expect(entry.failed).toBeU
ndefined();
    expect(await fs.readdir(backu
pDir)).toEqual([entry.backupFileName]);
    e
xpect(await fs.readFile(finalPath, 'utf8')).t
oBe('original-content');
  });

  it('records
 a null backup when the source vanishes befor
e the copy', async () => {
    const file = a
wait primeTracked('original-content');
    vi
.spyOn(fs, 'copyFile').mockImplementationOnce
(async () => {
      await fs.rm(file);
     
 throw Object.assign(new Error('source gone')
, { code: 'ENOENT' });
    });
    await serv
ice.trackEdit(file);

    const entry = servi
ce.getSnapshots()[0].trackedFileBackups['a.tx
t']!;
    expect(entry.backupFileName).toBeNu
ll();
    expect(entry.failed).toBeUndefined(
);
    expect(await fs.readdir(backupDir)).to
Equal([]);
  });

  it('cleans up a partial t
emporary file when the source vanishes mid-co
py', async () => {
    const file = await pri
meTracked('original-content');
    vi.spyOn(f
s, 'copyFile').mockImplementationOnce(async (
_src, target) => {
      await fs.writeFile(t
arget as string, 'partial');
      await fs.r
m(file);
      throw Object.assign(new Error(
'source gone'), { code: 'ENOENT' });
    });

    await service.trackEdit(file);

    const
 entry = service.getSnapshots()[0].trackedFil
eBackups['a.txt']!;
    expect(entry.backupFi
leName).toBeNull();
    expect(entry.failed).
toBeUndefined();
    expect(await fs.readdir(
backupDir)).toEqual([]);
  });
});


