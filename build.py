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
colors = dict(bg="04151F", bg2="061B27", s1="0E2533", s2="14303F", s3="1B3B4B", line="24485A",
              gold1="5EEAD4", gold2="14B8A6", gold3="0F766E", goldEdge="0B4F4A")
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
    Column(Modifier.verticalScroll(rememberScrollState())) {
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
}

@Composable
private fun InfoCard(m: Modifier, label: String, value: String, onClick: () -> Unit) {
    Slab(m, radius = 16.dp, onClick = onClick) {
        Column(Modifier.fillMaxWidth().padding(14.dp)) {
            Text(label, color = C.mute, fontSize = 12.sp)
            Text(value, color = C.gold1, fontSize = 14.sp, fontWeight = FontWeight.Bold, maxLines = 1, overflow = TextOverflow.Ellipsis)
        }
    }
}

'''
home = (ui / "Home.kt").read_text(encoding="utf-8")
a = home.index("@Composable\nfun HomeScreen(")
b = home.index("@Composable\nprivate fun StatCard(")
home = home[:a] + NEW + home[b:]
extra = "".join(f"import androidx.compose.{i}\n" for i in ["ui.draw.drawBehind", "ui.draw.clipToBounds", "ui.geometry.Offset"])
home = home.replace("import androidx.", extra + "import androidx.", 1)
(ui / "Home.kt").write_text(home, encoding="utf-8")
print("Source ready")
