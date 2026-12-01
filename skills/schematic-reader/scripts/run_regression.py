#!/usr/bin/env python3
"""schematic-reader 一键回归 harness：改完任何脚本先跑这个，全绿再说话。

覆盖：
  A. netlist_json.py 本地链路（.netlist.json：overview/comp/nc/xnet/erc）
  B. un_mcp.py MCP 链路（Altium/KiCad/Cadence 三格式 overview 计数 + erc）
  C. pdf_probe.py（L2 矢量 PDF / L3 扫描版判定 + 坏文件 exit 2）
  D. lceda_parse.py（eprj3 官方样例）
  E. 坏文件矩阵（un_mcp 预检 + netlist_json 坏 JSON，全部应 exit 2）
  F. P0 静默吞错防线（缺 .net 的 KiCad 必须 exit 2 且输出含 "No netlist"）

用法：
  python run_regression.py            # 全量
  python run_regression.py --quick    # 只跑 A/E/F（不依赖 MCP，秒级）

输出：绿/红表 + 汇总，任一红 exit 1。
"""
import argparse
import os
import subprocess
import sys
import tempfile

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

HERE = os.path.dirname(os.path.abspath(__file__))


def skip(name, path):
    """输入资产不在场 ⟹ 记 SKIP（未测），不记 FAIL；在场则必须跑。"""
    RESULTS.append((name, None, "样例缺失，跳过: %s" % path))

TESTDATA = os.path.normpath(os.path.join(HERE, "..", "testdata"))
PY = sys.executable

RESULTS = []


def run(name, cmd, expect_exit=0, must_contain=None, must_not_contain=None,
        env=None):
    """跑一条命令并断言 exit code 与输出内容。"""
    full_env = dict(os.environ)
    if env:
        full_env.update(env)
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8",
                           errors="replace", timeout=600, env=full_env)
        out = (r.stdout or "") + (r.stderr or "")
        ok = (r.returncode == expect_exit)
        if ok and must_contain:
            for s in must_contain:
                if s not in out:
                    ok = False
                    out += f"\n[断言失败] 输出缺少: {s!r}"
                    break
        if ok and must_not_contain:
            for s in must_not_contain:
                if s in out:
                    ok = False
                    out += f"\n[断言失败] 输出不应含: {s!r}"
                    break
        RESULTS.append((name, ok, out.strip()[:300]))
    except subprocess.TimeoutExpired:
        RESULTS.append((name, False, "TIMEOUT 600s"))
    return RESULTS[-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="只跑免 MCP 的快测")
    args = ap.parse_args()

    # 2026-10-24：原样例 pca10056.* 源自 Nordic nRF52840 DK 硬件参考设计，Nordic 下载页
    # 未提供任何再分发许可条款，不能随包分发——改用本包自带且已合规声明的
    # BeagleBone Black（CC BY-SA 4.0）数据。规模反而更大（312 网 / 385 器件 vs 236/344）。
    nets_json = os.path.join(TESTDATA, "beaglebone_black.netlist.json")
    pdf_l2 = os.path.join(TESTDATA, "schematic_l2.pdf")
    pdf_l3 = os.path.join(TESTDATA, "scanned_like.pdf")
    eprj3 = os.path.join(TESTDATA, "eprj3-format", "examples",
                         "easyeda-eprj3-project", "easyeda-eprj3-project.eprj3")
    eprj3_blink = os.path.join(TESTDATA, "eprj3-format", "examples", "blink",
                               "blink.eprj3")
    epcb2 = os.path.join(TESTDATA, "eprj3-format", "examples", "blink", "pcb",
                         "PCB1.epcb2")
    altium = os.path.join(TESTDATA, "altium_sample", "sample.PrjPCB")
    kicad = os.path.join(TESTDATA, "kicad_cm5", "CM5_MINIMA_3.kicad_pro")
    cadence = os.path.join(TESTDATA, "cadence_multio", "MULTIO.DSN")

    if not os.path.isdir(TESTDATA):
        print(f"ERROR: 找不到 testdata: {TESTDATA}")
        sys.exit(1)

    # ---- A. netlist_json 本地链路 ----
    nj = os.path.join(HERE, "netlist_json.py")
    run("A1 netlist_json overview(BBB 385/312)", [PY, nj, "overview", nets_json],
        must_contain=["器件总数: 385", "312"])
    run("A2 netlist_json comp U10", [PY, nj, "comp", nets_json, "U10"],
        must_contain=["U10", "PART_VALUE=PROT_TPD4S012"])
    run("A3 netlist_json nc", [PY, nj, "nc", nets_json],
        must_contain=["NC 引脚: 0"])
    # xnet --pin：穿透 0 个串联器件（该脚直连 USB0_DP），验证 pin→net 起点解析
    run("A4 netlist_json xnet --pin", [PY, nj, "xnet", nets_json, "--pin", "U10.1"],
        expect_exit=0, must_contain=["USB0_DP"])
    # xnet --net：验证串联穿透真实生效（BBB 上 VBUS ⟲ FB7 ⟲ USB1_PWR ⟲ FB8 ⟲ USB1_VBUS）
    run("A5 netlist_json xnet --net 穿透磁珠", [PY, nj, "xnet", nets_json,
                                                "--net", "VBUS"],
        expect_exit=0, must_contain=["USB1_VBUS", "FB7", "FB8"])
    # export-json：Cadence 三件套 → Universal Netlist JSON 桥接（自产快照可与本包
    # testdata/beaglebone_black.netlist.json 对照，排除周日 members 顺序性差异）
    run("A6 cadence export-json 桥接",
        [PY, os.path.join(HERE, "cadence_dat_parse.py"),
         os.path.join(TESTDATA, "cadence_dat"), "export-json"],
        expect_exit=0, must_contain=['"universalNetlistSchemaVersion": 2'])

    # ---- E. 坏文件矩阵（免 MCP，先跑）----
    bad = tempfile.NamedTemporaryFile(suffix=".json", delete=False, mode="w")
    bad.write('{"foo": 1}')
    bad.close()
    run("E1 netlist_json 坏JSON exit2", [PY, nj, "nets", bad.name],
        expect_exit=2)
    run("E2 netlist_json 缺文件 exit2", [PY, nj, "nets", "/tmp/definitely_missing.json"],
        expect_exit=2)
    run("E3 un_mcp 缺design exit2", [PY, os.path.join(HERE, "un_mcp.py"),
                                     "nets", "/tmp/definitely_missing.PrjPCB"],
        expect_exit=2)
    # 2026-10-24：原先硬指向 Nordic PCA10056 的 PrjPCB/SchDoc/sdk PDF，该资产已因
    # 许可未明示而移出本包。改为中性的"使用者自备资产"路径——不在包内即 SKIP，
    # 若使用者手上有任何 Altium 工程放进 testdata/altium_sample/ 即可自动开测。
    schdoc = os.path.join(TESTDATA, "altium_sample", "sample_sheet1.SchDoc")
    if os.path.exists(schdoc):
        run("E4 un_mcp 单SchDoc exit2", [PY, os.path.join(HERE, "un_mcp.py"), "nets", schdoc],
            expect_exit=2, must_contain=[".PrjPcb"])
    else:
        skip("E4 un_mcp 单SchDoc exit2", schdoc)
    run("E5 pdf_probe 缺文件 exit2", [PY, os.path.join(HERE, "pdf_probe.py"),
                                      "/tmp/definitely_missing.pdf"],
        expect_exit=2)
    fake_pdf = tempfile.NamedTemporaryFile(suffix=".pdf", delete=False, mode="w")
    fake_pdf.write("this is not a pdf")
    fake_pdf.close()
    # pymupdf 可能在隔离 venv（开发机）——pdf_probe 自身有自愈链，直接用当前解释器
    run("E6 pdf_probe 假PDF exit2", [PY, os.path.join(HERE, "pdf_probe.py"),
                                     fake_pdf.name],
        expect_exit=2)

    # ---- F. P0 静默吞错防线 ----
    with tempfile.TemporaryDirectory() as td:
        src = os.path.join(TESTDATA, "kicad_cm5", "CM5_MINIMA_3.kicad_pro")
        dst = os.path.join(td, "CM5_MINIMA_3.kicad_pro")
        if os.path.exists(src):
            with open(src, "rb") as fi, open(dst, "wb") as fo:
                fo.write(fi.read())
            run("F1 P0: 缺.net 必须 exit2 且含 No netlist",
                [PY, os.path.join(HERE, "un_mcp.py"), "overview", dst],
                expect_exit=2, must_contain=["No netlist"])

    # ---- I. 使用流程动线（v0.5.1）----
    um = os.path.join(HERE, "un_mcp.py")
    altium_dir = os.path.join(TESTDATA, "altium_sample")
    if os.path.isdir(altium_dir):
        run("I1 目录输入→扫出工程清单 exit2", [PY, um, "overview", altium_dir],
            expect_exit=2, must_contain=[".PrjPCB", "designs"])
    else:
        skip("I1 目录输入→扫出工程清单 exit2", altium_dir)
    kicad_net = os.path.join(TESTDATA, "kicad_cm5", "CM5_MINIMA_3.net")
    if os.path.exists(kicad_net):
        run("I2 裸 .net→拒识+kicad_pro 线索 exit2", [PY, um, "nets", kicad_net],
            expect_exit=2, must_contain=[".kicad_pro"])
    else:
        RESULTS.append(("I2 裸 .net", None, "样例缺失，跳过"))

    # ---- C. pdf_probe 档位判定 ----
    if os.path.exists(pdf_l2):
        run("C1 pdf_probe L2 矢量PDF", [PY, os.path.join(HERE, "pdf_probe.py"), pdf_l2],
            must_contain=["L2"])
    else:
        RESULTS.append(("C1 pdf_probe L2 矢量PDF", None, "样例缺失，跳过"))
    if os.path.exists(pdf_l3):
        run("C2 pdf_probe L3 扫描版", [PY, os.path.join(HERE, "pdf_probe.py"), pdf_l3],
            must_contain=["L3"])
    else:
        RESULTS.append(("C2 pdf_probe L3 扫描版", None, "样例缺失，跳过"))

    # ---- D. lceda eprj3 / epcb2（MIT 授权的上游示例工程）----
    for _tag, _path in (("easyeda-eprj3-project", eprj3), ("blink", eprj3_blink)):
        if os.path.exists(_path):
            run(f"D1 lceda_parse eprj3[{_tag}]",
                [PY, os.path.join(HERE, "lceda_parse.py"), _path],
                expect_exit=0, must_contain=["component_count"])
        else:
            RESULTS.append((f"D1 lceda_parse eprj3[{_tag}]", None, "样例缺失，跳过"))
    # D2 守 .epcb2 分支：2026-10-24 修过一个 NameError（parse_pcb_doc 漏定义 cid），
    # 该 bug 让"PCB pad→net"这条能力从来没跑通过；此用例即防它复发。
    if os.path.exists(epcb2):
        run("D2 lceda_parse epcb2(PCB pad→net)",
            [PY, os.path.join(HERE, "lceda_parse.py"), epcb2],
            expect_exit=0, must_contain=["pads", "nets"])
    else:
        RESULTS.append(("D2 lceda_parse epcb2", None, "样例缺失，跳过"))

    # ---- G. cadence_dat_parse（BeagleBone 三件套）----
    dat_dir = os.path.join(TESTDATA, "cadence_dat")
    cdp = os.path.join(HERE, "cadence_dat_parse.py")
    if os.path.exists(os.path.join(dat_dir, "pstxnet.dat")):
        run("G1 dat overview(312网/385器件)", [PY, cdp, dat_dir],
            must_contain=["网络总数: 312", "385"])
        run("G2 dat comp U5(AM3358)", [PY, cdp, dat_dir, "comp", "U5"],
            must_contain=["AM3358BZCZ100", "324"])
        run("G3 dat xnet VBUS", [PY, cdp, dat_dir, "xnet", "--net", "VBUS"],
            must_contain=["FB7", "P3"])
        run("G4 dat 坏目录 exit2", [PY, cdp, "/tmp/definitely_no_dat_here"],
            expect_exit=2)
    else:
        RESULTS.append(("G1-G4 cadence_dat", None, "样例缺失，跳过"))

    # ---- H. eagle_parse（Pi_Wedge XML）----
    eagle = os.path.join(TESTDATA, "eagle_sample", "Pi_Wedge.sch")
    ep = os.path.join(HERE, "eagle_parse.py")
    if os.path.exists(eagle):
        run("H1 eagle overview(28器件/20网)", [PY, ep, eagle],
            must_contain=["器件总数: 28", "20"])
        run("H2 eagle xnet SDA", [PY, ep, eagle, "xnet", "--net", "SDA"],
            must_contain=["JP3", "JP8"])
        fake_sch = tempfile.NamedTemporaryFile(suffix=".sch", delete=False, mode="w")
        fake_sch.write("LTspice not eagle\n")
        fake_sch.close()
        run("H3 eagle 非Eagle文件 exit2", [PY, ep, fake_sch.name],
            expect_exit=2, must_contain=["EAGLE"])
    else:
        RESULTS.append(("H1-H3 eagle_parse", None, "样例缺失，跳过"))

    # ---- B. MCP 三格式（--quick 跳过）----
    if not args.quick:
        um = os.path.join(HERE, "un_mcp.py")
        for nm, path, cmd, must in [
            # 不写死器件数：该样例需使用者自备（本包不分发的第三方 Altium 工程）
            ("B2 MCP KiCad overview(84)", kicad, [PY, um, "overview", kicad], ["器件总数: 84"]),
            ("B3 MCP Cadence overview", cadence, [PY, um, "overview", cadence], ["器件总数:"]),
            ("B4 MCP Altium erc --triage", altium, [PY, um, "erc", altium, "--triage"], ["需人工确认"]),
        ]:
            if os.path.exists(path):
                run(nm, cmd, must_contain=must)
            else:
                skip(nm, path)

    # ---- J. 安装目录同步自检（工作副本 vs ~/skills/）----
    import hashlib
    INST = os.path.expanduser("~/skills/schematic-reader")
    files = [("SKILL.md", os.path.join(HERE, os.pardir, "SKILL.md"),
              os.path.join(INST, "SKILL.md"))]
    for s in ("un_mcp.py", "pdf_probe.py", "netlist_json.py", "lceda_parse.py",
              "cadence_dat_parse.py", "eagle_parse.py", "run_regression.py"):
        files.append((s, os.path.join(HERE, s), os.path.join(INST, "scripts", s)))

    IN_PACK = os.path.isdir(os.path.join(HERE, os.pardir, os.pardir, os.pardir,
                                         ".codebuddy-plugin"))
    if IN_PACK or not os.path.isdir(INST):
        # 专家包内的副本不是"~/.qoder 独立安装"的工作副本，两者天然不同，
        # 拿安装目录比包内文件只会得到恒真的红，故此处记 SKIP 不记 FAIL。
        RESULTS.append(("J 安装目录同步自检", None,
                        "包内副本/未安装到 %s ⟹ 不适用，跳过" % INST))
    else:
        def md5(p):
            # 归一化换行再比：安装副本与仓库副本天然差 CRLF/LF，
            # 逐字节 md5 会把"只有行尾不同"判成内容不一致（假红）。
            with open(p, "rb") as f:
                return hashlib.md5(f.read().replace(b"\r\n", b"\n")).hexdigest()

        for name, src, dst in files:
            src, dst = os.path.normpath(src), os.path.normpath(dst)
            if not os.path.exists(dst):
                RESULTS.append((f"J 同步 {name}", False, f"安装目录缺文件: {dst}"))
            elif md5(src) != md5(dst):
                RESULTS.append((f"J 同步 {name}", False,
                                f"工作副本与安装目录不一致\n  {src}\n  {dst}\n  → cp 后再发布"))
            else:
                RESULTS.append((f"J 同步 {name}", True, ""))

    # ---- 汇总 ----
    print("\n" + "=" * 62)
    print("schematic-reader 回归结果")
    print("=" * 62)
    n_ok = n_fail = n_skip = 0
    for name, ok, out in RESULTS:
        if ok is None:
            mark, n_skip = "SKIP", n_skip + 1
        elif ok:
            mark, n_ok = "PASS", n_ok + 1
        else:
            mark, n_fail = "FAIL", n_fail + 1
        print(f"  [{mark}] {name}")
        if ok is False:
            print(f"         {out[:200]}")
    print("-" * 62)
    print(f"  PASS {n_ok} / FAIL {n_fail} / SKIP {n_skip}")
    sys.exit(1 if n_fail else 0)


if __name__ == "__main__":
    main()
