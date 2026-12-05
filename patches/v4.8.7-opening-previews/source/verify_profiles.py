"""Exercise thumbnail and detail lookup IDs from the reported screens against the real installer."""
import csv,hashlib,json,shutil,sys,tempfile
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from PIL import Image,ImageDraw
from profiles import image_state
from repair import assemble,REPORT,sha
from transaction import run

CASES = '''
d9_review_210_ger_ffg_f123_2015_essm
d9_review_132_fr_cvn_charles-de-gaulle_late
rn_ao_leaf
d9_review_1464_ita_av-8b
d9_review_1799_rnaf_f-16am
d9_review_1307_exp_rafale_c_greece
d9_review_2122_usn_p-3c_early
d9_review_1410_h34
d9_review_1413_hn_mh-60r
d9_review_2122_usn_p-3c_late
d9_review_2126_usn_p8_2027
d9_review_2143_usn_sh-2f_mef
d9_review_1370_fr_sa-319_greece
d9_review_1750_rn_aw159
d9_review_1264_boeing_rc135_early
d9_review_1857_schiebel_s100_early
d9_review_1648_raaf_e-7a_uk
'''.split()
MORE = '''d9_review_1648_raaf_e-7a_turkey d9_review_1263_boeing_rc135 d9_review_1263_boeing_rc135_uk
d9_review_1305_exp_rafale_b_greece d9_review_1320_fr_aliaca'''.split()

def check(oldhost):
    with tempfile.TemporaryDirectory() as tmp:
        temp=Path(tmp)
        mod=temp/'Steam/steamapps/common/Sea Power/Sea Power_Data/StreamingAssets/DCM_UnitUnlock_Kotlin'
        profile=mod/'ui/profiles'
        profile.mkdir(parents=True);(mod/'vessels').mkdir()
        host=mod/'SeaPower.UnitUnlock.dll';shutil.copyfile(oldhost,host)
        healthy='d9_review_208_ger_ffg_f123_2007'
        mixed='d9_review_207_ger_ffg_f123_1994'
        unknown='not_in_any_reference'
        ids=CASES+MORE+[healthy,mixed,unknown]
        (mod/'dcm90_registry.tsv').write_text('DCM90-ROSTER-1\n'+''.join(k+'\tUS\tair\t1972\t2050\t1\t1\tservice\ta\tb\n' for k in ids))
        good=profile/(healthy+'.png')
        im=Image.new('RGB',(560,152),(45,96,130))
        ImageDraw.Draw(im).ellipse((34,52,500,108),fill=(211,196,155));im.save(good)
        before=sha(good)
        # Real generator palette in both supported aspect constraints.
        for key,size in [(CASES[0],(640,84)),(CASES[10],(265,220))]:
            im=Image.new('RGBA',size)
            draw=ImageDraw.Draw(im);draw.rectangle((0,2,size[0]-1,size[1]-2),fill=(123,131,140,255))
            draw.rectangle((9,9,44,42),fill=(143,151,160,255));im.save(profile/(key+'.png'))
            assert image_state(profile/(key+'.png'))=='단일 메시'
        # An explicitly supplied full image takes priority over the bundled variant.
        stock=mod.parent/'original/ui/profiles';stock.mkdir(parents=True)
        shutil.copyfile(good,stock/(mixed+'.png'))
        (profile/(CASES[5]+'.png')).write_bytes(b'broken png')
        Image.new('RGBA',(640,80)).save(profile/(CASES[2]+'.png'))
        original={p.relative_to(mod):sha(p) for p in mod.rglob('*') if p.is_file()}
        pending,notes,_=assemble(mod)
        for k in CASES+MORE:assert 'ui/profiles/'+k+'.png' in pending,k
        assert any(r[0]==unknown and r[3]=='게임 내 확인 필요' for r in REPORT)
        state=temp/'state'
        run('apply',mod,state)
        for k in CASES+MORE:assert image_state(profile/(k+'.png'))=='정상',k
        assert sha(good)==before and sha(profile/(mixed+'.png'))==before
        assert not assemble(mod)[0], 'Installer must converge on the first run'
        assert not (profile/(unknown+'.png')).exists()
        assert sha(host)!=original[host.relative_to(mod)]
        run('undo',mod,state)
        assert original=={p.relative_to(mod):sha(p) for p in mod.rglob('*') if p.is_file()}
        print('PASS:',len(CASES),'reported selections +',len(MORE),'related selections, exact artwork precedence, complete install, idempotent reinstall, rollback')
if __name__=='__main__':check(Path(sys.argv[1]))
