"""Run the extracted Windows pack's Python entry point against supported local layouts."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from zipfile import ZipFile

archive, project = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
def digest(raw):
    return hashlib.sha256(raw).hexdigest()
def snapshot(folder):
    return {p.relative_to(folder).as_posix():digest(p.read_bytes()) for p in folder.rglob("*") if p.is_file()}
with tempfile.TemporaryDirectory() as temp:
    root=Path(temp)
    with ZipFile(archive) as z: z.extractall(root)
    tools=next(root.glob("DCM*/tools")); sys.path.insert(0,str(tools))
    from locale_ini import decode,layout
    from helicopter import readable_image
    game=root/"Sea Power"
    assets=game/"Sea Power_Data/StreamingAssets"
    lang=assets/"DCM한글패치"; mod=assets/"DCM_UnitUnlock_Kotlin"
    lang.mkdir(parents=True)
    env=dict(os.environ,LOCALAPPDATA=str(root/"settings"),PYTHONDONTWRITEBYTECODE="1")
    def run(mode,ok=True,path=None):
        p=subprocess.run([sys.executable,"-B",str(tools/"start.py"),mode,str(path or game)],env=env,capture_output=True,text=True)
        assert (p.returncode==0)==ok,(p.stdout,p.stderr,mode)
        return p.stdout
    overlays=[project/p/"SONSSAM_DCM_Korean.dll" for p in ("korean483/input","korean484/work/built","preview485/work/ko")]
    target=(project/"message486/work/SONSSAM_DCM_Korean.dll").read_bytes()
    shipdir=project/"message486/work/hosts"
    variants=sorted(shipdir.glob("*.dll"))
    known="SONSSAM_DCM_Korean.dll"
    sessions=[(overlays[0],None),(overlays[1],None),(overlays[2],None)]
    sessions += [(overlays[1+i%2],f) for i,f in enumerate(variants)]
    for i,(overlay,variant) in enumerate(sessions):
        shutil.copyfile(overlay,lang/known)
        manifest={"profile":"keep","files":[{"path":known,"sha256":"before","size":1},{"path":"keep.txt","size":8}]}
        (lang/"PACKAGE_MANIFEST.json").write_text(json.dumps(manifest))
        if variant is not None:
            mod.mkdir(exist_ok=True)
            (mod/"dcm90_registry.tsv").write_text("DCM90-ROSTER-1\n")
            shutil.copyfile(project/"korean484/work/built"/variant.name,mod/"SeaPower.UnitUnlock.dll")
            (mod/"language_ko").mkdir(exist_ok=True)
            (mod/"language_ko/aircraft_names.ini").write_bytes("[other]\r\nDefault=기존,기존\r\n".encode("utf-8-sig"))
            if i%2:
                (mod/"aircraft").mkdir(exist_ok=True)
                (mod/"aircraft/usn_sh-3j.ini").write_bytes(b"[General]\nUnitType=Helicopter\n// existing\n")
        before=snapshot(assets)
        assert "적용 가능" in run("check") and before==snapshot(assets)
        assert "적용 완료" in run("apply")
        assert (lang/known).read_bytes()==target
        assert json.loads((lang/"PACKAGE_MANIFEST.json").read_bytes())["files"][0]["sha256"]==digest(target)
        if variant is not None:
            assert (mod/"SeaPower.UnitUnlock.dll").read_bytes()==variant.read_bytes()
            for language, expected in (("language_ko","SH-3J 시 킹,SH-3J"),("language_en","SH-3J Sea King,SH-3J")):
                _,labels,_=layout(decode((mod/language/"aircraft_names.ini").read_bytes())[0])
                assert labels[("usn_sh-3j","default")][0][-1]==expected
                assert labels[("usn_sh-3j","type")][0][-1] and labels[("usn_sh-3j","squadron1")][0][-1].startswith("SH-3J")
                if language=="language_ko": assert labels[("other","default")][0][-1]=="기존,기존"
            _,sq,ends=layout(decode((mod/"aircraft/usn_sh-3j_squadrons.ini").read_bytes())[0])
            assert int(sq[("general","numberofsquadrons")][0][-1])==sum(s.startswith("squadron") for s in ends)
            assert readable_image(mod/"ui/profiles/usn_sh-3j.png")
            if i%2: assert (mod/"aircraft/usn_sh-3j.ini").read_bytes().endswith(b"// existing\n")
        patched=snapshot(assets); assert "0개" in run("apply") and patched==snapshot(assets)
        assert "복원 완료" in run("undo") and snapshot(assets)==before
        shutil.rmtree(mod,ignore_errors=True)
    (lang/known).write_bytes(b"unrecognized custom overlay"); before=snapshot(assets)
    run("apply",False); assert snapshot(assets)==before
    shutil.copyfile(overlays[-1],lang/known); mod.mkdir();(mod/"SeaPower.UnitUnlock.dll").write_bytes(b"custom host")
    before=snapshot(assets); run("apply",False); assert before==snapshot(assets)
    print("PASS 3 standalone overlay and 5 combined host installations, fingerprints, language/squadrons, repeat, exact rollback and unknown versions.")
