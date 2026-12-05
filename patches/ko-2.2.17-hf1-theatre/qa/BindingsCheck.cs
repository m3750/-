using System;
using System.IO;
using System.Linq;
using System.Reflection;
using System.Xml;
using System.Text;
using System.Collections.Generic;
class BindingsCheck {
 const BindingFlags All = BindingFlags.Static | BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic;
 static void Main(string[] args) {
  var stock=Assembly.LoadFrom(Path.GetFullPath(args[0]));
  var ko=Assembly.LoadFrom(Path.GetFullPath(args[1]));
  Func<string,Type> type=n=>ko.GetType("SONSSAM.SeaPower.Korean."+n,true);
  var dict=type("TranslationDictionary").GetMethod("Load",All).Invoke(null,new[]{type("DictionaryData").GetMethod("Open",All).Invoke(null,null)});
  type("OverlayHooks").GetField("Data",All).SetValue(null,dict);
  var postfix=type("OverlayHooks").GetMethod("XamlReadPostfix",All);
  Directory.CreateDirectory(args[2]);
  Console.WriteLine(stock.ManifestModule.ModuleVersionId);
  foreach(string name in stock.GetManifestResourceNames().Where(n=>n.EndsWith(".xaml"))) {
   string input;
   using(var reader=new StreamReader(stock.GetManifestResourceStream(name)))input=reader.ReadToEnd();
   object[] pars={input,name};
   postfix.Invoke(null,pars);
   string result=(string)pars[0];
   File.WriteAllText(Path.Combine(args[2],name+".stock"),input);
   File.WriteAllText(Path.Combine(args[2],name+".ko"),result);
  }
 }
}
