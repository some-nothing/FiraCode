# 在公司內網建置 Fira Code 6.2 (Apple Silicon macOS)

基準：upstream tag `6.2`（`eee6db9`，見 `BASELINE.txt`），改動清單見 `INTERNAL_CHANGES.md`。

## 需要預先準備（因為 build 時只能經 proxy 取得）

整個 build 只需要兩樣東西：**Python 3.12**，以及 pip 上的 **15 個 wheel**（共 17.4 MB）。不需要 brew formula、npm、Maven、Docker、git submodule 或任何 `git+https://` 依賴。

| 項目 | 內容 | 請 proxy 放行的清單 |
|---|---|---|
| Python 3.12 | 公司核可版本（python.org pkg / `brew install python@3.12` / pipeline image） | 由你們決定 |
| 15 個 wheel | `requirements.lock`（每個檔案都有 sha256） | `deps/wheels-macos-arm64-cp312.sha256` |

`deps/README.md` 列出每個套件的用途與授權；所有版本都用 `pip-audit`（PyPI + OSV）確認過沒有已知漏洞（2026-12-15）。放行前請再跑一次。

為什麼不能直接用 upstream 的 `bootstrap_macos.sh`：它安裝 `git+https://github.com/googlefonts/gftools`（沒有 pin 的 branch head）、Pillow 5.4.1、requests 2.21.0、urllib3 1.24.1 等（光這四個就有 169 個已公開 advisory）、沒有 pin 的 fontmake/fontbakery，還有第三方 brew tap。

## 步驟

```sh
# 1. 一次性：建立 venv（不含 pip）。--require-hashes --only-binary，任何檔案 hash 不符就直接失敗。
#    之後自動執行 script/harden_venv.py，把掃描器會報 ERROR 的第三方程式碼刪除/修掉，讓 venv 掃描為 0 ERROR。
#    若公司有 pip mirror：export PIP_INDEX_URL=https://...
./script/bootstrap_macos.sh

# 2. 建置 6 個 weight 的 TTF (約 40 秒)，並驗證版本/ligature/等寬/hinting
./script/build.sh                  # 只建一種：./script/build.sh Regular

# 3. 打包：Fira_Code_v6.2.zip + SHA256SUMS
./script/package.sh
```

版本號來自 `VERSION`（不是 git tag）。`script/verify_fonts.py` 會在輸出不是 `Version 6.002` 時讓 build 失敗。
build 使用固定的 `SOURCE_DATE_EPOCH`，同一台機器上連續兩次 build 的字型 sha256 完全相同（已驗證）。第一次在 Mac 上 build 後，請把 `SHA256SUMS` 存起來當作你們的基準。

## 安全掃描（全程離線）

```sh
pip install semgrep flawfinder          # 用公司核可的版本
python3 security/fetch_dep_sources.py   # 選用：抓 15 個套件的 sdist 原始碼（驗 lock 裡的 sha256，不執行任何東西）
./security/scan.sh                      # 有 ERROR / flawfinder level>=4 就 exit 1
```

規則檔（p_default / p_security-audit / p_python）**不在 git 裡**：`p_default.yml` 內含範例 Slack webhook 字串，會被 GitHub push protection 與多數 secret scanner 擋下。請依 `security/semgrep-rules/README.md` 用其他管道帶進來（hash 在 `SHA256SUMS`），之後掃描不需連 semgrep.dev。2026-12-15 的結果與判讀見 `security/SCAN_REPORT.md`。

## 已知限制

* 輸出**不是**與官方 6.2 release 逐位元相同。我拿 npm 套件 `firacode@6.2.0` 的 TTF 比對過：glyph 數、字型版本、feature、cmap、等寬屬性都一致；差異是 outline 微幅不同（面積差 ≤0.17%）、77 個 glyph 名稱不同、3 個組合符號（U+0335、U+0336、`uni0326.case`）寬度由 1200 變 0、少了 DSIG。細節見 `INTERNAL_CHANGES.md`。
* 為了讓 6.2 能被現代 fontmake 編譯，`FiraCode.glyphs` 改了 16 行（見 `INTERNAL_CHANGES.md`），代價是 16 個 `cvNN` feature 少了 UI 顯示名稱。
* 只輸出靜態 TTF。Variable font、woff/woff2、OTF 都拿掉了。
* 我是在 Linux 上驗證的（同樣的 lock、同樣的 Python 3.12、同樣的腳本）。macOS arm64 的 wheel 只做了「可解析、hash 正確、可下載」的驗證，沒有在真正的 Mac 上跑過。
