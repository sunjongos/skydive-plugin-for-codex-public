// Windows x64, .NET Framework 4. No service, capture, clipboard, browser, model or web client.
using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.Threading;
using System.Windows.Automation;

static class Local72 {
    static string Key(string s) {
        return Regex.Replace((s??"").Normalize(NormalizationForm.FormKC).ToLowerInvariant(),@"\s+","");
    }
    static readonly string[] Names={"계산기","메모장","엑셀","워드","파워포인트","그림판"};
    static readonly string[] Titles={"calculator|계산기","notepad|메모장","excel|엑셀","word|워드","powerpoint|파워포인트","paint|그림판"};
    static readonly string[] Apps={"calculatorapp|calculator","notepad","excel","winword","powerpnt","mspaint"};
    static readonly string[] Actions={"찾기","확대","축소","이전페이지","다음페이지"};
    static readonly string[] English={"find","zoomin","zoomout","previouspage","nextpage"};
    static readonly string[] Digits={"영|공|zero","일|one","이|two","삼|three","사|four","오|five","육|six","칠|seven","팔|eight","구|nine"};
    static bool Has(string set,string key){return set.Split('|').Contains(key);}
    static bool Clinical(string s) {
        string k=Regex.Replace(Key(s),@"[^a-z가-힣0-9]","");
        return Regex.IsMatch(k,"emr|ocs|ehr|pacs|clinical|infinitt|patient|mhis|hismain|chart|의무기록|진료|전자차트|환자|처방|경과기록|이엠알|오씨에스|오시에스|회진|차트|병동오더");
    }
    static bool Secret(string s) {
        return Regex.IsMatch(Key(s),@"otp|2fa|password|authenticator|은행|인증|비밀번호|로그인|결제|송금|계좌|암호|주민|등록번호|전화번호|연락처|뱅킹|ahnlab|nprotect|veraport|touchen|safetransaction|bitwarden|keepass|1password|keychain|@|\d{6}");
    }
    sealed class Block:Exception {public Block(string reason):base(reason){}}
    static void Need(bool ok,string why){if(!ok)throw new Block(why);}
    sealed class Task {public int app,scroll; public string[] labels; public bool guide;}
    static Task Parse(string input) {
        string q=Key(input);
        Need(!Regex.IsMatch(q,"그만|멈|중지|중단|정지|취소|손떼|손을떼|내가할게|잠깐|기다려|스톱|스탑|stop|cancel|pause|하지마|누르지|말고|아니|금지"),"stop");
        Need(!Clinical(q)&&!Secret(q),"protected");
        Need(input.Length<=96&&!input.Any(Char.IsControl),"invalid");
        int a=Array.FindIndex(Names,n=>q.StartsWith(n,StringComparison.Ordinal));
        Need(a>=0,"specify_app");
        q=Regex.Replace(q.Substring(Names[a].Length),@"^(창에서|창을|에서|창|의)","");
        Match w=Regex.Match(q,@"^(위로|아래로)([1-5]칸)?스크롤(해줘|해주세요|해)?[.!]?$");
        if(w.Success)return new Task{app=a,scroll=(w.Groups[1].Value=="위로"?1:-1)*(w.Groups[2].Success?w.Groups[2].Value[0]-'0':3)};
        Match m=Regex.Match(q,@"^(찾기|확대|축소|이전페이지|다음페이지|[0-9]{1,5})(버튼)?(을|를|이|은|는)?(?:(위치(?:만)?알려(?:줘|주세요)|어디야|어딨어|어디(?:에)?있(?:어|어요|나요)|위치는|위치|찾아줘)[?]?|(?:눌러|클릭해|클릭)(줘|주세요)?[.!]?)$");
        Need(m.Success,"unsupported");
        string label=m.Groups[1].Value;
        bool digit=Char.IsDigit(label[0]);
        Need(!digit||a==0,"not_calculator");
        bool guide=m.Groups[4].Success;
        Need(!guide||!digit||label.Length==1,"one_target_required");
        return new Task{app=a,guide=guide,labels=digit?label.Select(c=>c.ToString()).ToArray():new[]{label}};
    }
    static bool Same(string actual,string key) {
        string a=Key(actual);
        if(a==key)return true;
        if(Char.IsDigit(key[0]))return Has(Digits[key[0]-'0'],a);
        int i=Array.IndexOf(Actions,key);
        return i>=0&&a==English[i];
    }
    // Each button is looked up twice; stale, ambiguous or moved targets never use coordinates.
    sealed class Hit {
        public int x,y;
        public string id;
        public Action fire;
    }
    interface Surface {
        void Check();
        Hit Lookup(string key);
        void Scroll(int amount);
    }
    sealed class Fake:Surface {
        internal string fault="",invoked="";
        int scans;
        public void Check(){Need(fault!="clinical","clinical_context");}
        public Hit Lookup(string label) {
            Check(); scans++;
            Need(fault!="duplicate","ambiguous");
            return new Hit{x=90,y=40,id=label+(fault=="moved"?scans.ToString():""),
                fire=delegate{invoked+=label;if(fault=="unknown")throw new Exception();}};
        }
        public void Scroll(int n){Need(fault!="focus","focus_changed");invoked+=n.ToString();}
    }
    [StructLayout(LayoutKind.Sequential)] struct Point {public int x,y;}
    [StructLayout(LayoutKind.Sequential)] struct Rect {public int left,top,right,bottom;}
    [StructLayout(LayoutKind.Sequential,CharSet=CharSet.Unicode)]
    struct MonitorInfo {
        public int size;
        public Rect bounds,work;
        public uint flags;
        [MarshalAs(UnmanagedType.ByValTStr,SizeConst=32)] public string device;
    }
    [DllImport("user32.dll")] static extern IntPtr MonitorFromWindow(IntPtr hwnd,uint flags);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern bool GetMonitorInfo(IntPtr monitor,ref MonitorInfo info);
    [DllImport("dwmapi.dll")] static extern int DwmGetWindowAttribute(IntPtr h,int what,out Rect bounds,int size);
    static int display;
    static bool Inside(Rect b,Rect r) {
        return r.left>=b.left&&r.top>=b.top&&r.right<=b.right&&r.bottom<=b.bottom&&r.left<r.right&&r.top<r.bottom;
    }
    static bool Fits(int n,MonitorInfo info,Rect window) {
        return n>0&&String.Equals(info.device,@"\\.\DISPLAY"+n,StringComparison.OrdinalIgnoreCase)&&Inside(info.bounds,window);
    }
    static bool OnDisplay(IntPtr h) {
        if(display==0)return true;
        var monitor=MonitorFromWindow(h,0);
        var info=new MonitorInfo{size=Marshal.SizeOf(typeof(MonitorInfo))};
        Rect bounds;
        return monitor!=IntPtr.Zero&&GetMonitorInfo(monitor,ref info)&&
            DwmGetWindowAttribute(h,9,out bounds,Marshal.SizeOf(typeof(Rect)))==0&&Fits(display,info,bounds);
    }
    delegate bool Visitor(IntPtr h,IntPtr data);
    [DllImport("user32.dll")] static extern bool EnumWindows(Visitor v,IntPtr arg);
    [DllImport("user32.dll")] static extern bool IsWindowVisible(IntPtr h);
    [DllImport("user32.dll")] static extern bool IsIconic(IntPtr h);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] static extern int GetWindowText(IntPtr h,StringBuilder b,int len);
    [DllImport("user32.dll")] static extern uint GetWindowThreadProcessId(IntPtr h,out uint pid);
    [DllImport("user32.dll")] static extern bool GetCursorPos(out Point p);
    [DllImport("user32.dll")] static extern IntPtr WindowFromPoint(Point p);
    [DllImport("user32.dll")] static extern IntPtr GetAncestor(IntPtr h,uint flag);
    [DllImport("user32.dll")] static extern IntPtr GetForegroundWindow();
    [DllImport("user32.dll")] static extern bool PostMessage(IntPtr h,uint msg,IntPtr wp,IntPtr lp);
    [DllImport("user32.dll")] static extern IntPtr SetThreadDpiAwarenessContext(IntPtr dpi);
    sealed class Real:Surface {
        int app;
        IntPtr hwnd;
        uint pid;
        string title;
        Point initial;
        static Point Cursor() {
            Point p;
            Need(GetCursorPos(out p)&&!(p.x>=0&&p.x<=4&&p.y>=0&&p.y<=4),"user_override");
            return p;
        }
        public Real(int a) {
            app=a;
            Need(SetThreadDpiAwarenessContext(new IntPtr(-4))!=IntPtr.Zero,"dpi");
            initial=Cursor();
            Check();
        }
        public void Check() {
            var hits=new List<IntPtr>();
            var b=new StringBuilder(1024);
            string current="";
            bool veto=false;
            bool complete=EnumWindows(delegate(IntPtr h,IntPtr data){
                if(!IsWindowVisible(h))return true;
                int n=GetWindowText(h,b,b.Capacity);
                if(n==0)return true;
                string name=b.ToString();
                if(n>=b.Capacity-1||Clinical(name)){veto=true;return false;}
                string lower=name.Trim().ToLowerInvariant();
                if(Titles[app].Split('|').Any(t=>lower==t||lower.EndsWith(" - "+t,StringComparison.Ordinal))){
                    if(OnDisplay(h)){hits.Add(h);current=name;}
                }
                return true;
            },IntPtr.Zero);
            Need(!veto,"clinical_or_unknown");
            Need(complete&&hits.Count==1&&!Secret(current)&&!IsIconic(hits[0])&&OnDisplay(hits[0]),"no_unique_app");
            uint p;
            Need(GetWindowThreadProcessId(hits[0],out p)!=0&&p!=0,"window_changed");
            using(var proc=Process.GetProcessById((int)p))
                Need(Has(Apps[app],proc.ProcessName.ToLowerInvariant()),"app_denied");
            if(hwnd==IntPtr.Zero){hwnd=hits[0];pid=p;title=current;}
            Need(hwnd==hits[0]&&p==pid&&title==current,"window_changed");
            Point pos=Cursor();
            double dx=pos.x-initial.x,dy=pos.y-initial.y;
            Need(dx*dx+dy*dy<=48*48,"user_override");
        }
        public Hit Lookup(string label) {
            Check();
            var root=AutomationElement.FromHandle(hwnd);
            Need(root!=null&&root.Current.ProcessId==pid,"window_changed");
            var walker=TreeWalker.ControlViewWalker;
            var queue=new Queue<AutomationElement>();
            queue.Enqueue(root);
            int count=1;
            var timer=Stopwatch.StartNew();
            Hit hit=null;
            while(queue.Count>0) {
                Need(timer.ElapsedMilliseconds<2000,"tree_timeout");
                var node=queue.Dequeue();
                var item=node.Current;
                if(item.ProcessId!=pid||item.IsOffscreen||item.IsPassword)continue;
                if(item.ControlType==ControlType.Button&&item.IsEnabled&&Same(item.Name,label)){
                    Need(hit==null,"ambiguous");
                    var rect=item.BoundingRectangle;
                    Need(!rect.IsEmpty&&rect.Width>0&&rect.Height>0,"no_position");
                    var target=node;
                    hit=new Hit{x=(int)(rect.Left+rect.Width/2),y=(int)(rect.Top+rect.Height/2),
                        id=String.Join(".",node.GetRuntimeId().Select(i=>i.ToString()).ToArray()),
                        fire=delegate{
                            object action;
                            Need(target.TryGetCurrentPattern(InvokePattern.Pattern,out action),"unsupported_button");
                            Check();
                            var c=target.Current;
                            Need(c.ProcessId==pid&&c.IsEnabled&&!c.IsPassword&&!c.IsOffscreen&&Same(c.Name,label),"stale");
                            ((InvokePattern)action).Invoke();
                        }};
                }
                if(item.ControlType==ControlType.Document||item.ControlType==ControlType.Edit)continue;
                for(var child=walker.GetFirstChild(node);child!=null;child=walker.GetNextSibling(child)){
                    Need(++count<=500&&timer.ElapsedMilliseconds<2000,"tree_limit");
                    queue.Enqueue(child);
                }
            }
            Check();
            Need(hit!=null,"not_found");
            return hit;
        }
        public void Scroll(int amount){
            Check();
            Point p=Cursor();
            IntPtr child=WindowFromPoint(p);
            uint owner;
            Need(GetWindowThreadProcessId(child,out owner)!=0&&owner==pid&&GetAncestor(child,2)==hwnd&&
                GetForegroundWindow()==hwnd&&p.x==initial.x&&p.y==initial.y,"focus_changed");
            Need(PostMessage(child,0x020A,new IntPtr((amount*120)<<16),new IntPtr((p.y<<16)|(p.x&65535))),"scroll_rejected");
        }
    }
    static int done;
    static bool pending;
    static string Execute(Task t,Surface w,bool fast) {
        w.Check();
        if(t.scroll!=0){pending=true;w.Scroll(t.scroll);pending=false;done++;w.Check();}
        else foreach(string key in t.labels){
            var before=w.Lookup(key);
            if(t.guide)return "position "+before.x+" "+before.y;
            if(!fast&&done>0)Thread.Sleep(240);
            var fresh=w.Lookup(key);
            Need(before.id==fresh.id&&before.x==fresh.x&&before.y==fresh.y,"stale");
            w.Check();pending=true;fresh.fire();pending=false;done++;w.Check();
        }
        return "invoked "+done+" unverified";
    }
    static string Test(){
        int passed=0;
        var info=new MonitorInfo{device=@"\\.\DISPLAY1",bounds=new Rect{left=-1920,top=0,right=0,bottom=1080}};
        var box=new Rect{left=-1900,top=0,right=-50,bottom=1080};
        Need(Fits(1,info,box),"display_1");passed++;
        Need(!Fits(2,info,box),"display_2");passed++;
        box.right=1;Need(!Fits(1,info,box),"cross_display");passed++;
        box.left=20;box.right=500;Need(!Fits(1,info,box),"moved_display");passed++;
        foreach(string s in new[]{"OCS","EMR","PACS","진료","환자","오씨에스","멈춰","보내줘","취소","삭제","클릭하지마","말고","결제","저장해줘","처방","창 닫기"}){
            try{Parse("계산기에서 7 눌러줘 "+s);throw new Exception();}catch(Block){passed++;}
        }
        foreach(string fault in new[]{"clinical","moved","duplicate","focus","unknown"}){
            done=0;pending=false;
            var w=new Fake{fault=fault};
            bool rejected=false;
            try{Execute(Parse(fault=="focus"?"메모장에서 위로 스크롤":"계산기에서 7 눌러줘"),w,true);}
            catch(Exception){rejected=true;}
            Need(rejected&&w.invoked==(fault=="unknown"?"7":"")&&pending==(fault=="unknown"||fault=="focus"),"fixture");
            passed++;
        }
        foreach(string s in new[]{"계산기에서 707 눌러줘","메모장에서 아래로 2칸 스크롤","워드에서 확대 버튼 위치 알려줘"}){
            done=0;pending=false;
            var w=new Fake();
            string reply=Execute(Parse(s),w,true);
            Need(s.StartsWith("계")?w.invoked=="707":s.StartsWith("메")?w.invoked=="-2":reply=="position 90 40"&&w.invoked=="","fixture");
            passed++;
        }
        done=0;pending=false;
        return "pass "+passed+" simulated";
    }
    [MTAThread] static int Main(string[] args){
        Console.OutputEncoding=new UTF8Encoding(false);
        try{
            if(args.Length==1&&args[0]=="test"){Console.WriteLine(Test());return 0;}
            if(args.Length==1&&args[0]=="check"){
                Need(Environment.Is64BitProcess&&typeof(AutomationElement).Assembly!=null,"windows_uia");
                Console.WriteLine("Skydive Local 7.3.0 | Windows x64 | UIA | offline");return 0;
            }
            if(args.Length==0||args[0]=="--help"){
                Console.WriteLine("Skydive-Local check | test | plan | demo [--fast] | run --office [--monitor=1] [--fast]. UTF-8 stdin. No live actions in demo.");
                return 0;
            }
            if(args[0]=="run"&&args.Length>=3&&Regex.IsMatch(args[2],@"^--monitor=[1-9][0-9]?$")){
                display=Int32.Parse(args[2].Substring(10));
                args=args.Where((arg,index)=>index!=2).ToArray();
            }
            bool fast=args.Last()=="--fast";
            bool live=args[0]=="run";
            Need((live&&args.Length==(fast?3:2)&&args[1]=="--office")||
                 (args[0]=="plan"&&args.Length==1)||(args[0]=="demo"&&args.Length==(fast?2:1)),"mode");
            string line;
            if(Console.IsInputRedirected){
                var reader=new System.IO.StreamReader(Console.OpenStandardInput(),new UTF8Encoding(false,true),true);
                char[] buf=new char[1025];
                int len=reader.ReadBlock(buf,0,buf.Length);
                Need(len<buf.Length,"too_long");
                line=new String(buf,0,len).TrimEnd('\r','\n');
            }else line=Console.ReadLine()??"";
            Task task=Parse(line);
            if(args[0]=="plan"){
                Console.WriteLine("plan "+(task.guide?"guide":task.scroll!=0?"scroll":"invoke")+" only");return 0;
            }
            Surface driver=live?(Surface)new Real(task.app):new Fake();
            Console.WriteLine((live?"":"demo ")+Execute(task,driver,fast));
            return 0;
        }catch(Exception e){
            Console.WriteLine("hold "+(e is Block?e.Message:"unavailable")+" done="+done+(pending?" uncertain":"")+" no-retry");
            return 2;
        }
    }
}
