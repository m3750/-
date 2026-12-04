using System;
using System.IO;
using System.Reflection;
using System.Linq;
class NestedTest {
    const BindingFlags All=BindingFlags.Public|BindingFlags.NonPublic|BindingFlags.Instance|BindingFlags.Static;
    static void Main(string[] a){
        var project=Assembly.LoadFile(Path.GetFullPath(a[0])).GetType("DCM90s.Projects.Pick",true);
        var fix=Assembly.LoadFile(Path.GetFullPath(a[1])).GetType("DCM90s.Patch482.Fixes",true);
        var cap=project.Assembly.GetType("DCMKorean483.Captions");
        var normalized=cap.GetMethod("Display",All).Invoke(null,new object[]{"[IF] Type 43급"});
        if(!Equals(normalized,"[IF] 43형 구축함"))throw new Exception(normalized.ToString());
        var formatted=fix.GetMethod("Korean",All).Invoke(null,new object[]{"DDG-54 Curtis Wilbur"});
        if(!Equals(formatted,"DDG-54 커티스 윌버"))throw new Exception(formatted.ToString());
        var signature=fix.GetMethod("Signature",All);
        object[] args={"Radar_eu_TRS-3D_32", "eu_TRS-3D_32"}; signature.Invoke(null,args);
        if(!Equals(args[1],"TRS-3D/32"))throw new Exception(Convert.ToString(args[1]));
        var pick=System.Runtime.Serialization.FormatterServices.GetUninitializedObject(project);
        var fld=project.GetFields(All).Single(f=>f.Name=="<Text>k__BackingField");
        fld.SetValue(pick,"Bergamini급");
        if(!Equals(project.GetMethod("get_Text",All).Invoke(pick,null),"베르가미니급"))throw new Exception("research card");
        Console.WriteLine("PASS embedded 90s ship details, intelligence sensor and research card");
    }
}
