using System;
using System.Collections;
using System.IO;
using System.Xml;
using HarmonyLib;
using System.Linq;
using System.Reflection;
using System.Runtime.Serialization;
class OffersTrial {
 static Assembly a;
 const BindingFlags B=BindingFlags.Instance|BindingFlags.Static|BindingFlags.Public|BindingFlags.NonPublic;
 static Type T(string s){return a.GetType("DynamicCampaignMod."+s,true);}
 static object New(string t){return Activator.CreateInstance(T(t),true);}
 static object Blank(string t){return FormatterServices.GetUninitializedObject(T(t));}
 static object Get(object x,string n){return x.GetType().GetField(n,B).GetValue(x);}
 static void Set(object x,string n,object y){var f=x.GetType().GetField(n,B); if(f.FieldType.IsEnum)y=Enum.Parse(f.FieldType,(string)y); f.SetValue(x,y);}
 static void Add(object x,string n,object y){((IList)Get(x,n)).Add(y);}
 static object Invoke(object x,string n,params object[] p){return x.GetType().GetMethods(B).Single(m=>m.Name==n&&m.GetParameters().Length==p.Length&&m.GetParameters().Select((v,i)=>p[i]==null||v.ParameterType.IsInstanceOfType(p[i])).All(ok=>ok)).Invoke(x,p);}
 static void Run(int choice,bool ui, string side, int phases){
 var state=New("Core.State.CampaignState");
 Set(state,"Mode","TheatreCommander");Set(state,"PlayerSideId",side);Set(state,"Now",new DateTime(1985,6,1));
 var def=New("Core.Data.CampaignDefinition"); Set(state,"Definition",def);
 var sim=Blank("Core.Sim.CampaignSim");Set(sim,"State",state);
 var adm=Blank("Core.Sim.Admiralty");Set(adm,"_state",state);Set(sim,"Admiralty",adm);
 var list=new object[3]; for(var i=0;i<3;i++){
  var op=New("Core.State.AdmiraltyOperation");list[i]=op;Set(op,"Id",10+i);Set(op,"SideId",side);Set(op,"Name","Test "+i);Set(op,"Status","Offered");Set(op,"Template","SeaControl");
  for (int j=0;j<phases;j++){var phaseId=100+10*i+j;var phase=New("Core.State.AdmiraltyOrder");Set(phase,"Id",phaseId);Set(phase,"OperationId",10+i);Set(phase,"SideId",side);Set(phase,"Kind","Barrier");Set(phase,"Status","Pending");Set(phase,"Title","Screen "+i);Set(phase,"DurationHours",24.0);
  Add(state,"AdmiraltyOrders",phase);Add(op,"Phases",phaseId);}Add(state,"Operations",op);
 }
 if(ui) {var vm=Activator.CreateInstance(T("UI.Strategy.AdmiraltyViewModel"),B,null,new object[]{sim,null,null,null},null);
 Invoke(vm,"BuildOffers",state);
 var offers=(IList)Invoke(vm,"get_Offers");
 if(offers.Count!=3)throw new Exception("expected 3 cards: "+offers.Count);
 var cmd=Invoke(offers[choice],"get_SelectCommand"); Invoke(cmd,"Execute",new object[]{null});
 if(!object.ReferenceEquals(Invoke(vm,"get_SelectedOperation"),list[choice]))throw new Exception("wrong selection");
 var brief=Invoke(vm,"get_Brief"); if(Invoke(brief,"get_AnswerVisibility").ToString()!="Visible")throw new Exception("accept button hidden"); var accept=Invoke(brief,"get_AcceptCommand"); Invoke(accept,"Execute",new object[]{null});}
 var msg=ui?"":Invoke(adm,"Accept",list[choice]);
 var states=list.Select(o=>Get(o,"Status").ToString()).ToArray();
 Console.WriteLine(side+"/"+phases+" phases pick="+(choice+1)+" "+string.Join(",",states)+" "+msg);
 if(states[choice]!="Active"||states.Count(x=>x=="Active")!=1||states.Any(x=>x=="Offered"))throw new Exception("choice assertion");
 }
 static void EnableKorean() {
 var k=Assembly.LoadFrom(Path.GetFullPath("SONSSAM_DCM_Korean.dll"));
 Func<string,Type> kt=n=>k.GetType("SONSSAM.SeaPower.Korean."+n,true);
 var open=kt("DictionaryData").GetMethod("Open",B);
 using(var stream=(Stream)open.Invoke(null,null)) {
 var data=kt("TranslationDictionary").GetMethod("Load",B).Invoke(null,new object[]{stream});kt("OverlayHooks").GetField("Data",B).SetValue(null,data);
 }
 var doc=new XmlDocument();using(var stream=(Stream)open.Invoke(null,null))doc.Load(stream);
 var tr=new HarmonyMethod(kt("OverlayHooks").GetMethod("LiteralTranspiler",B));
 var hooks=new Harmony("dcm90s.qa.offers");
 var target=kt("ReflectionKeys").GetMethod("Find",B);
 var ot=kt("Local.KoreanOverlay");
 var route=ot.GetMethod("InstallReviewedLiteral",B);var overlay=FormatterServices.GetUninitializedObject(ot);
 Set(overlay,"harmony",hooks);var map=ot.GetField("installedHooks",B);map.SetValue(overlay,Activator.CreateInstance(map.FieldType));
 int count=0;
 foreach(XmlElement e in doc.SelectNodes("/dictionary/method")) {
 var name=e.GetAttribute("context");
 var filter=Environment.GetEnvironmentVariable("QA_ONLY");if(!string.IsNullOrEmpty(filter)&&!name.Contains(filter))continue;
 var skip=Environment.GetEnvironmentVariable("QA_SKIP");if(!string.IsNullOrEmpty(skip)&&name.Contains(skip))continue;
 if(!(name.StartsWith("DynamicCampaignMod.UI.Strategy.AdmiraltyViewModel::")||name.StartsWith("DynamicCampaignMod.Core.Sim.Admiralty::")||name.StartsWith("DynamicCampaignMod.UI.Strategy.OrderBrief::")||name.StartsWith("DynamicCampaignMod.UI.Strategy.OrderCard::")))continue;
 var method=(MethodBase)target.Invoke(null,new object[]{a,name});
 if(method==null)throw new Exception("Missing target "+name);
 if(route==null)hooks.Patch(method,transpiler:tr);else route.Invoke(overlay,new object[]{method});
 count++;
 }
 if(route!=null){
 var mark=T("UI.Strategy.AdmiraltyViewModel").GetMethod("MarkGiven",B);
 if(Harmony.GetPatchInfo(mark)!=null)throw new Exception("phase iteration has a hook");
 var fact=New("UI.Strategy.FactLine");
 Invoke(fact,"set_Extra","   +24 h given");
 if((string)Invoke(fact,"get_Extra")!="   기한 +24시간")throw new Exception("Korean extension text");
 Invoke(fact,"set_Extra","other");if((string)Invoke(fact,"get_Extra")!="other")throw new Exception("unrelated text changed");
 }
 Console.WriteLine("KO scoped translation methods "+count);
 }
 static bool RecordError(object __0){throw new InvalidOperationException("Game command error: "+__0);}
 static void SetLogger(){
 var log=a.GetType("DynamicCampaignMod.ModLog",true);
 a.GetType("DynamicCampaignMod.Plugin",true).GetField("Log",B).SetValue(null,FormatterServices.GetUninitializedObject(log));
 new Harmony("fixture.error").Patch(log.GetMethod("LogError",B),prefix:new HarmonyMethod(typeof(OffersTrial).GetMethod("RecordError",B)));
 }
 static int Main(string[] args){try{a=Assembly.LoadFrom(Path.GetFullPath(args[0]));SetLogger();if(args.Contains("ko"))EnableKorean();int failed=0;foreach(string side in new[]{"blue","red"})foreach(int phases in new[]{1,3})for(int i=0;i<3;i++){try{Run(i,args.Length>1,side,phases);}catch(Exception e){failed++;Console.WriteLine(side+"/"+phases+" phases pick="+(i+1)+" ERROR "+e.GetBaseException().Message.Split('\n')[0]);}}Console.WriteLine("Failed "+failed+"/12");return failed==0?0:1;}catch(Exception e){Console.WriteLine(e.GetBaseException());return 1;}}
}
