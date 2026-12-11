import json
import shutil
import sys
import tempfile
from pathlib import Path

def run(release,ini_root,host,native):
    sys.path.insert(0,str(release.resolve()))
    import install
    from ini_delta import canonical, edit
    delta=json.loads((release/'delta.json').read_text())
    with tempfile.TemporaryDirectory() as tmp:
        game=Path(tmp)/'사용자 라이브러리'/'steamapps'/'common'/'Sea Power'
        assets=game/'Sea Power_Data'/'StreamingAssets'
        src=assets/'DCM_UnitUnlock_Kotlin'
        src.mkdir(parents=True)
        (game/'Sea Power.exe').touch()
        shutil.copy2(host,src/'SeaPower.UnitUnlock.dll')
        shutil.copy2(ini_root/'dcm90_registry.tsv',src)
        workshop=game.parent.parent/'workshop/content/1286220/3813157776'
        workshop.mkdir(parents=True);shutil.copy2(native,workshop/'DynamicCampaignMod.dll')
        for name in delta:
            path=src/name;path.parent.mkdir(exist_ok=True);shutil.copy2(ini_root/name,path)
        before=install.installed_files(src)
        install.install(game)
        target=assets/install.NAME
        manifest=install.installed_files(target)
        for name,rule in delta.items():
            assert edit((target/name).read_bytes(),rule['fields'],reverse=True)==(src/name).read_bytes()
        print('PASS every INI round-trips byte for byte; source hashes intact')
        assert before==install.installed_files(src)
        install.install(game)
        assert manifest==install.installed_files(target)
        name=next(iter(delta))
        sample=src/name
        raw=sample.read_bytes();sample.write_bytes(raw+b'\nforeign_update=1\n')
        try:install.install(game)
        except ValueError: pass
        else:raise AssertionError('changed source accepted')
        assert manifest==install.installed_files(target)
        sample.write_bytes(b'\xef\xbb\xbf'+raw.removeprefix(b'\xef\xbb\xbf').replace(b'\r\n',b'\n').replace(b'\n',b'\r\n'))
        install.install(game)
        assert canonical((target/name).read_bytes())==delta[name]['result']
        sample.write_bytes(raw)
        install.install(game,True)
        assert not target.exists() and before==install.installed_files(src)
        install.install(game,True)
        print('PASS reinstall, changed source refusal, BOM/CRLF, rollback and repeated removal')
        (workshop/'DynamicCampaignMod.dll').write_bytes(b'new build')
        try:install.install(game)
        except ValueError:pass
        else:raise AssertionError('wrong native accepted')
        assert not target.exists()
        print('PASS unrecognized game build leaves no partial overlay')
if __name__=='__main__':
    run(*(Path(p) for p in sys.argv[1:]))
