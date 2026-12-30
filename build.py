import re, glob, os, subprocess, pathlib
src = open(glob.glob("*Source*Code*.txt")[0], encoding="utf-8").read().replace("\r\n", "\n")
body, patch = src.split("\n===== PATCH:", 1)
parts = re.split(r"^===== FILE: (.+?) =====\n", body, flags=re.M)
root = pathlib.Path("ics-openvpn")
for name, text in zip(parts[1::2], parts[2::2]):
    f = root / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text.strip("\n") + "\n", encoding="utf-8")
patch = patch[patch.index("diff --git"):].rstrip("\n") + "\n"
(root / "yv.patch").write_text(patch, encoding="utf-8")
if not os.environ.get("DRY"):
    subprocess.run(["git", "apply", "--recount", "--whitespace=nowarn", "yv.patch"], cwd=root, check=True)

res = root / "main/src/yourvpn/res"
(res / "drawable-nodpi").mkdir(parents=True, exist_ok=True)
(res / "drawable-nodpi/shahg.xml").write_text('<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="48dp" android:height="48dp" android:viewportWidth="48" android:viewportHeight="48"><path android:fillColor="#14B8A6" android:pathData="M24,0a24,24 0,1 0,0.01 0z"/></vector>\n')

ui = root / "main/src/yourvpn/java/com/yourvpn/app/ui"
# Teal dark theme
theme = (ui / "Theme.kt").read_text(encoding="utf-8")
colors = dict(bg="F8F7F2", bg2="EEF3EF", s1="FFFFFF", s2="FFFFFF", s3="E3ECE8", line="E1E8E5", edge="D5DEDA",
              ink="14262B", ink2="2C4248", mute="5F7378", dim="8A9A9E",
              gold1="2DB5A3", gold2="14907F", gold3="0F766E", goldEdge="0B4F4A")
for k, v in colors.items():
    theme = re.sub(rf"(val {k} = Color\(0xFF)[0-9A-F]{{6}}", rf"\g<1>{v}", theme)
(ui / "Theme.kt").write_text(theme, encoding="utf-8")

# New home screen
NEW = '''@Composable
fun HomeScreen(
    st: VpnUi, list: ListState, picked: Server?,
    onPower: () -> Unit, onServers: () -> Unit, onSettings: () -> Unit,
    onQuick: (Server) -> Unit, open: (String) -> Unit,
) {
    var now by remember { mutableLongStateOf(System.currentTimeMillis()) }
    LaunchedEffect(st.phase) { while (st.phase == Phase.ON) { now = System.currentTimeMillis(); delay(1000) } }
    Column(Modifier.fillMaxSize()) {
    Column(Modifier.weight(1f).verticalScroll(rememberScrollState())) {
        Box(Modifier.fillMaxWidth().height(250.dp).clipToBounds().drawBehind {
            val c = Offset(size.width / 2, size.height * .72f)
            listOf(.72f, .54f, .37f).forEach { drawCircle(C.gold2.copy(alpha = .16f), size.width * it, c) }
        }) {
            Row(Modifier.fillMaxWidth().padding(18.dp), verticalAlignment = Alignment.CenterVertically) {
                Text("YOUR VPN", color = C.ink, fontSize = 20.sp, fontWeight = FontWeight.Black, modifier = Modifier.weight(1f))
                Slab(radius = 15.dp, depth = 4.dp, onClick = onSettings) {
                    Box(Modifier.size(42.dp), contentAlignment = Alignment.Center) { Ico(I.GEAR, C.ink2, 20.dp) }
                }
            }
            Box(Modifier.align(Alignment.BottomCenter)) { PowerButton(st.phase, onPower) }
        }
        Column(Modifier.padding(horizontal = 18.dp)) {
            val status = when (st.phase) {
                Phase.ON -> "Connected  |  " + clock((now - st.since).coerceAtLeast(0))
                Phase.CONNECTING -> st.msg.ifEmpty { "Connecting" }
                Phase.ERROR -> st.msg
                Phase.OFF -> "Tap to connect"
            }
            Text(status, color = C.ink, fontSize = 18.sp, textAlign = TextAlign.Center,
                modifier = Modifier.fillMaxWidth().padding(vertical = 14.dp))

            val s = st.server.takeIf { st.phase != Phase.OFF } ?: picked
            Slab(Modifier.fillMaxWidth(), onClick = onServers) {
                Row(Modifier.fillMaxWidth().padding(14.dp), verticalAlignment = Alignment.CenterVertically) {
                    if (s != null) { ServerFlag(s, 38.dp); Spacer(Modifier.width(12.dp)) }
                    Column(Modifier.weight(1f)) {
                        Text("Selected Location", color = C.mute, fontSize = 12.sp)
                        Text(s?.country ?: "Fastest server", color = C.ink, fontSize = 17.sp, fontWeight = FontWeight.Bold)
                    }
                    Ico(I.CHEV, C.ink2, 18.dp)
                }
            }
            Spacer(Modifier.height(12.dp))
            val best = remember(list.servers) { quickList(list).firstOrNull() }
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                InfoCard(Modifier.weight(1f), "Smart Location", best?.country ?: "Loading") { best?.let(onQuick) }
                InfoCard(Modifier.weight(1f), if (st.phase == Phase.ON) "VPN IP" else "Your IP", st.ip.ifEmpty { "..." }) {}
            }
            Spacer(Modifier.height(12.dp))
            Row(horizontalArrangement = Arrangement.spacedBy(12.dp)) {
                StatCard(Modifier.weight(1f), I.DOWN, "Download", rateText(st.rxRate), bytesText(st.rx), C.green2)
                StatCard(Modifier.weight(1f), I.UP, "Upload", rateText(st.txRate), bytesText(st.tx), C.blue2)
            }
            Spacer(Modifier.height(18.dp))
            ChannelCard(open)
            MadeBy(open)
        }
    }
    Row(Modifier.fillMaxWidth().background(C.s1).padding(vertical = 8.dp)) {
        NavItem(Modifier.weight(1f), I.BOLT, "VPN", true) {}
        NavItem(Modifier.weight(1f), I.GLOBE, "Locations", false, onServers)
        NavItem(Modifier.weight(1f), I.PLAY, "Channel", false) { open(CHANNEL) }
        NavItem(Modifier.weight(1f), I.GEAR, "About", false, onSettings)
    }
    }
}

@Composable
private fun NavItem(m: Modifier, icon: I, label: String, on: Boolean, onClick: () -> Unit) {
    Column(m.clickable(onClick = onClick).padding(4.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Ico(icon, if (on) C.gold3 else C.mute, 20.dp)
        Text(label, color = if (on) C.gold3 else C.mute, fontSize = 11.sp)
    }
}

@Composable
private fun InfoCard(m: Modifier, label: String, value: String, onClick: () -> Unit) {
    Slab(m, radius = 16.dp, onClick = onClick) {
        Column(Modifier.fillMaxWidth().padding(14.dp)) {
            Text(label, color = C.mute, fontSize = 12.sp)
            Text(value, color = C.gold3, fontSize = 14.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

'''
home = (ui / "Home.kt").read_text(encoding="utf-8")
a = home.index("@Composable\nfun HomeScreen(")
b = home.index("@Composable\nprivate fun StatCard(")
home = home[:a] + NEW + home[b:]
extra = "".join(f"import androidx.compose.{i}\n" for i in ["ui.draw.drawBehind", "ui.draw.clipToBounds", "ui.geometry.Offset", "foundation.clickable", "foundation.background", "foundation.layout.fillMaxSize"] if f"import androidx.compose.{i}\n" not in home)
home = home.replace("import androidx.", extra + "import androidx.", 1)
(ui / "Home.kt").write_text(home, encoding="utf-8")
# Light look + Technical Clan channel
java = root / "main/src/yourvpn/java"
for f in java.rglob("*.kt"):
    t = f.read_text(encoding="utf-8")
    for old, new in [("2A1A00","FFFFFF"),("1B1300","FFFFFF"),("14110A","FFFFFF"),("123526","DDF2EC"),("0C2419","D0EFE4"),
                     ("04140D","A9D6C6"),("1C2E28","DDF2EC"),("12201B","CDEBE3"),("2A1416","FFFFFF"),("1A0E12","FFFFFF"),
                     ("0E0608","D5DEDA"),("4A2326","F1CACA")]:
        t = t.replace("Color(0xFF" + old + ")", "Color(0xFF" + new + ")")
    t = t.replace("darkColorScheme", "lightColorScheme")
    t = t.replace("https://www.youtube.com/@shahgideas", "https://youtube.com/@technicalclan")
    t = t.replace('"SHAHG on YouTube"', '"Technical Clan on YouTube"')
    t = t.replace('"Free videos on AI tools, apps and ways to earn online"', '"Subscribe for new videos"')
    t = t.replace('"SHAHG",', '"Technical Clan",').replace('Text("SHAHG",', 'Text("Technical Clan",').replace('Text("Made by ",', 'Text("",')
    t = t.replace('Text("  ·  Free and open source",', 'Text("",')
    t = t.replace("""Modifier.fillMaxWidth().padding(top = 18.dp, bottom = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {""",
        """Modifier.fillMaxWidth().padding(top = 18.dp, bottom = 8.dp), horizontalAlignment = Alignment.CenterHorizontally) {
        Text("Based on YOUR VPN by SHAHG, OpenVPN for Android (GPL v2)", color = C.mute, fontSize = 10.sp)""")
    if "enableEdgeToEdge()" in t:
        bar = "androidx.activity.SystemBarStyle.light(0, 0)"
        t = t.replace("enableEdgeToEdge()", f"enableEdgeToEdge({bar}, {bar})")
    f.write_text(t, encoding="utf-8")
for f in res.rglob("*.xml"):
    t = f.read_text(encoding="utf-8").replace("#070B14", "#F8F7F2")
    t = t.replace('windowLightStatusBar">false', 'windowLightStatusBar">true')
    f.write_text(t, encoding="utf-8")
(res / "drawable-nodpi/shahg.xml").write_text('<vector xmlns:android="http://schemas.android.com/apk/res/android" android:width="48dp" android:height="48dp" android:viewportWidth="48" android:viewportHeight="48"><path android:fillColor="#14907F" android:pathData="M24,0a24,24 0,1 0,0.01 0z"/><path android:fillColor="#FFFFFF" android:pathData="M13,14h22v6h-8v16h-6V20h-8z"/></vector>\n')
# TC VPN PRO name + logo
import base64
LOGO = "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"
(res / "drawable-nodpi/tc_logo.png").write_bytes(base64.b64decode(LOGO))
(res / "drawable-nodpi/shahg.xml").unlink()
(res / "drawable-nodpi/shahg.png").write_bytes(base64.b64decode(LOGO))
icon = res / "mipmap-anydpi-v26/ic_yv.xml"
icon.write_text('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@color/tc_navy" />\n    <foreground android:drawable="@drawable/tc_logo" />\n</adaptive-icon>\n', encoding="utf-8")
(res / "values/tc.xml").write_text('<resources><color name="tc_navy">#06184A</color></resources>\n')
CREDIT = "Based on YOUR VPN by SHAHG"
for f in list(java.rglob("*.kt")) + list(res.rglob("*.xml")):
    t = f.read_text(encoding="utf-8").replace(CREDIT, "@@CREDIT@@").replace("YOUR VPN", "TC VPN PRO").replace("@@CREDIT@@", CREDIT)
    if "fun Logo(" in t:
        a = t.index("fun Logo(")
        a = t.rfind("@Composable", 0, a)
        z = t.find("\n}\n", a) + 3
        t = t[:a] + """@Composable
fun Logo(size: Dp = 40.dp) {
    Image(painterResource(R.drawable.tc_logo), "TC VPN PRO", Modifier.size(size))
}
""" + t[z:]
    t = t.replace('Text("TC VPN PRO", color = C.ink, fontSize = 20.sp, fontWeight = FontWeight.Black, modifier = Modifier.weight(1f))',
                  'Logo(72.dp); Text("TC VPN PRO", color = C.ink, fontSize = 18.sp, fontWeight = FontWeight.Black, modifier = Modifier.weight(1f))')
    f.write_text(t, encoding="utf-8")
print("Source ready")
