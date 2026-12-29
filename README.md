# ASUS X555LB Linux (Zorin OS 18.2 / Ubuntu 24.04) 安裝與硬體驅動指南

本文件整理 **ASUS X555LB** 筆電安裝 **Zorin OS 18.2 Core**（基於 Ubuntu 24.04 LTS / Noble）的完整安裝程序、官方下載點、已實測驗證的穩定版硬體驅動設定，以及核心更新卡開機時的排錯與救援方式。

> **實測環境**
> - **機型**：ASUSTeK COMPUTER INC. `X555LB`（BIOS `X555LB.204`）
> - **處理器**：Intel Core i5-5200U @ 2.20GHz（Broadwell-U）
> - **作業系統**：Zorin OS 18.2 Core 64-bit（Ubuntu 24.04.x 基底）
> - **驗證核心**：`7.0.0-44-generic`、`7.0.0-56-generic`（HWE）
> - **驗證日期**：2026-12-28

---

## 一、硬體與穩定版驅動總覽

以下為本機實測可穩定運作的驅動組合：

| 硬體項目 | 型號與 PCI / USB ID | 穩定版驅動 / 套件 | 實測版本 | 狀態 | 備註 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **CPU 微碼** | Intel Core i5-5200U | `intel-microcode` | `3.20260210.0ubuntu0.24.04.1` | 正常 | 系統內建自動更新（Microcode `0x2f`） |
| **內建顯示卡** | Intel HD Graphics 5500 (`8086:1616`) | `i915` + Mesa / `intel-media-va-driver` | Mesa `25.2.8` | 正常 | 核心內建，支援硬體解碼與桌面加速 |
| **獨立顯示卡** | NVIDIA GeForce 940M / GM108M (`10de:1347`) | **`nvidia-driver-580`** + `linux-modules-nvidia-580-generic-hwe-24.04` | `580.196.07` | 正常 | **務必安裝以取代 `nouveau`**；PRIME 預設 `on-demand` |
| **無線網卡 (Wi-Fi)** | Broadcom BCM43142 (`14e4:4365`) | **`broadcom-sta-dkms`**（模組 `wl`） | `6.30.223.271` | 正常 | 需關閉 BIOS Secure Boot；支援 7.0 核心 DKMS |
| **有線網卡** | Realtek RTL8111/8168 (`10ec:8168`) | `r8169` | 核心內建 | 正常 | 開箱即用 |
| **音效卡** | Intel Broadwell-U / Wildcat Point-LP HD Audio | `snd_hda_intel` | 核心內建 | 正常 | 開箱即用 |
| **讀卡機** | Realtek RTS5129 (`0bda:0129`) | `rtsx_usb` / `rtsx_usb_sdmmc` | 核心內建 | 正常 | 開箱即用 |
| **視訊鏡頭** | Realtek USB Camera (`0bda:57b5`) | `uvcvideo` | 核心內建 | 正常 | 開箱即用 |
| **藍牙 (Bluetooth)** | Broadcom BCM43142A0 (`04ca:2006`) | `btusb` + 額外韌體檔 `BCM43142A0-04ca-2006.hcd` | 需手動補韌體 | 需補檔 | 預設缺少 `.hcd` 韌體檔，詳見下方第五節 |

---

## 二、官方 ISO 下載點與開機隨身碟製作

### 1. 官方下載點（Zorin OS 18.2 Core 64-bit）
- **官方下載頁**：https://zorin.com/os/download/
- **台灣國網中心官方鏡像（NCHC Taipei，推薦）**：
  https://free.nchc.org.tw/zorinos/18/Zorin-OS-18.2-Core-64-bit.iso
- **Kernel.org 全球官方鏡像**：
  https://mirrors.edge.kernel.org/zorinos-isos/18/Zorin-OS-18.2-Core-64-bit.iso
- **檔案大小**：約 `4.23 GB`（`3.94 GiB`），使用 **8 GB 以上** 隨身碟即可。
- **官方 SHA256 校驗碼**：
  ```text
  af074bb908490b31a9ccb0ae728b77a0928c8b53b35d0a527e772c94b01bbeac
  ```

### 2. 下載與驗證（Linux 終端機）
```bash
mkdir -p ~/Downloads
curl -fL -C - -o ~/Downloads/Zorin-OS-18.2-Core-64-bit.iso \
  "https://free.nchc.org.tw/zorinos/18/Zorin-OS-18.2-Core-64-bit.iso"

# 比對 SHA256 校驗碼
echo "af074bb908490b31a9ccb0ae728b77a0928c8b53b35d0a527e772c94b01bbeac  $HOME/Downloads/Zorin-OS-18.2-Core-64-bit.iso" | sha256sum -c -
```

### 3. 製作可開機 USB 隨身碟
- **在 Windows 上**：使用 [Rufus](https://rufus.ie/) 或 [balenaEtcher](https://etcher.balena.io/) 選擇上述 ISO 寫入隨身碟。
- **在 Linux 上**：
  ```bash
  # 1. 先確認隨身碟代號（例如 /dev/sdb，請務必確認不要選錯系統碟 /dev/sda！）
  lsblk -o NAME,SIZE,TRAN,MODEL

  # 2. 卸載隨身碟分區（以 /dev/sdb 為例）
  sudo umount /dev/sdb* 2>/dev/null || true

  # 3. 寫入混合式 ISO 並強制同步
  sudo dd if=~/Downloads/Zorin-OS-18.2-Core-64-bit.iso of=/dev/sdb bs=4M status=progress oflag=sync conv=fsync
  sync
  ```

---

## 三、BIOS 設定與系統安裝程序

1. **進入 BIOS / 開機選單**：
   - ASUS X555LB 開機時按 **`F2`** 進入 BIOS，按 **`Esc`** 叫出一次性開機選單。
2. **建議 BIOS 設定**：
   - **Secure Boot**：設為 **`Disabled`**（避免 Broadcom Wi-Fi `wl` 與第三方核心模組無法載入）。
   - **Fast Boot**：若無法順利從 USB 開機，可先設為 `Disabled`。
   - **SATA Mode**：保持 `AHCI`。
3. **從 USB 開機安裝**：
   - 建議選擇 **Try or Install Zorin OS (modern NVIDIA drivers)**，若開機畫面卡住，請改選 **Safe Graphics**（會帶入 `nomodeset`）先完成系統安裝，進桌面後再依下方步驟安裝正式驅動。
   - 安裝精靈中可勾選「安裝第三方硬體與 Wi-Fi 驅動程式」。

---

## 四、系統安裝後必要驅動設定

### 1. 安裝 NVIDIA GeForce 940M 官方穩定版驅動（最重要）

#### 為什麼一定要裝 `nvidia-driver-580`？
- **避開 `nouveau` 凍結問題**：系統預設的開源驅動 `nouveau` 在 GeForce 940M（Maxwell GM108M）上會頻繁出現 `MMIO read of 00000000 FAULT`，並在升級到較新 HWE 核心（如 `7.0.0-56-generic`）時會直接導致**開機卡在初始畫面凍結**。
- **為什麼選 `580` 而不是 `470` 或 `590+`？**
  - `nvidia-driver-580` 是 NVIDIA 支援 Maxwell（940M）架構的**最新且最終長期支援（LTS）分支**（`590+` 已停止支援 Maxwell）。
  - Ubuntu 24.04 官方套件庫直接提供 `linux-modules-nvidia-580-generic-hwe-24.04` 預編譯核心模組，完整支援 `7.0.0` HWE 核心。
  - 舊版 `nvidia-driver-470` 已過舊且未提供 `7.0.0` 預編譯模組，不建議安裝。

#### 安裝指令
```bash
sudo apt update
sudo apt install -y linux-modules-nvidia-580-generic-hwe-24.04 nvidia-driver-580
sudo reboot
```

#### 驗證是否生效
重開機後執行：
```bash
nvidia-smi
prime-select query
```
正常應顯示 `NVIDIA GeForce 940M`、`Driver Version: 580.xxx`，且 `prime-select query` 為 `on-demand`（日常使用省電的 Intel 內顯，需要時自動調用獨顯）。

---

### 2. Broadcom BCM43142 無線網卡驅動（Wi-Fi）

若安裝後找不到 Wi-Fi，先插有線網路或手機 USB 網路共享，執行：
```bash
sudo apt update
sudo apt install -y broadcom-sta-dkms
sudo modprobe -r b43 b43legacy bcma ssb 2>/dev/null || true
sudo modprobe wl
```

確認已安裝並對目前核心編譯完成：
```bash
dkms status
lspci -nnk -d 14e4:4365
```
`Kernel driver in use` 應顯示為 `wl`。

---

### 3. Broadcom BCM43142A0 藍牙韌體補丁（選用）

Linux 核心預設不包含 Broadcom BCM43142A0（USB ID `04ca:2006`）的專有藍牙韌體，開機日誌會出現：
```text
Bluetooth: hci0: BCM: firmware Patch file not found, tried:
Bluetooth: hci0: BCM: 'brcm/BCM43142A0-04ca-2006.hcd'
```
- **若不需要藍牙**：可忽略此訊息，不影響系統穩定性。
- **若需要使用藍牙**：可從社群整理的 Broadcom 韌體庫下載對應的 `.hcd` 檔案放入 `/lib/firmware/brcm/`：
  ```bash
  sudo mkdir -p /lib/firmware/brcm
  sudo curl -fL -o /lib/firmware/brcm/BCM43142A0-04ca-2006.hcd \
    "https://github.com/winterheart/broadcom-bt-firmware/raw/master/brcm/BCM43142A0-04ca-2006.hcd"
  sudo reboot
  ```

---

## 五、GRUB 防呆設定與核心更新救援方式

為了避免日後自動升級核心後萬一遇到相容性問題而無法開機，強烈建議保留 **GRUB 選單顯示 5 秒**：

### 1. 開啟 GRUB 開機選單顯示 5 秒
```bash
sudo cp /etc/default/grub /etc/default/grub.bak
sudo sed -i 's|^GRUB_TIMEOUT_STYLE=.*|GRUB_TIMEOUT_STYLE=menu|' /etc/default/grub
sudo sed -i 's|^GRUB_TIMEOUT=.*|GRUB_TIMEOUT=5|' /etc/default/grub
sudo update-grub
```

### 2. 未來更新核心卡在開機畫面時的 3 種保底解法
1. **切回上一版舊核心（最快）**：
   - 開機看到 GRUB 選單 → 選 **Advanced options for Zorin** → 選擇**上一個版本的正常核心**（非 recovery mode）。
2. **臨時跳過問題硬體驅動（僅影響當次開機）**：
   - 在 GRUB 選單停在要開機的核心上按 **`e`**，找到 `linux ... quiet splash` 那一行，在尾端空一格加上對應參數後按 **`Ctrl + X`** 開機：
     - 跳過開源 NVIDIA 驅動：`module_blacklist=nouveau`
     - 跳過所有顯卡 KMS（萬用保底畫面）：`nomodeset`
     - 跳過 Broadcom Wi-Fi 模組：`module_blacklist=wl`
     - （選用）刪掉 `quiet splash` 可直接看到開機卡在哪一行。
3. **進 Recovery Mode 救援**：
   - 在 **Advanced options for Zorin** 選 `(recovery mode)` → 選 `resume` 即可用 `nomodeset` 安全進桌面除錯。

### 3. 確認沒問題後，切回預設開最新核心
若曾經手動鎖定舊核心，想恢復預設自動啟動最新核心：
```bash
sudo sed -i 's|^GRUB_DEFAULT=.*|GRUB_DEFAULT=0|' /etc/default/grub
sudo update-grub
```

---

## 六、Wine 版 LINE 中文輸入與截圖貼上設定（X11 / NVIDIA 環境）

安裝 NVIDIA 專有驅動後，桌面環境預設會以 **X11** 執行。若使用 Wine（如 `wine-stable` 11.0）執行 Windows 版 LINE，建議一併套用以下兩個已實測驗證的設定：

### 1. 改用 Fcitx5 + 新酷音（解決 X11 下 IBus 無法在 LINE 打中文）
```bash
sudo apt update
sudo apt install -y fcitx5 fcitx5-chewing fcitx5-frontend-all fcitx5-config-qt
im-config -n fcitx5
```

預先建立新酷音設定檔、放大候選字體（`Sans 18`）並啟用 XIM On-The-Spot：
```bash
mkdir -p ~/.config/fcitx5/conf

cat <<'EOF' > ~/.config/fcitx5/profile
[Groups/0]
Name=Default
Default Layout=us
DefaultIM=chewing

[Groups/0/Items/0]
Name=keyboard-us
Layout=

[Groups/0/Items/1]
Name=chewing
Layout=

[GroupOrder]
0=Default
EOF

cat <<'EOF' > ~/.config/fcitx5/conf/classicui.conf
Vertical Candidate List=False
WheelForPaging=True
Font="Sans 18"
MenuFont="Sans 15"
TrayFont="Sans Bold 11"
ShowLayoutNameInIcon=True
UseInputMethodLanguageToDisplayText=True
Theme=default
PerScreenDPI=True
EOF

cat <<'EOF' > ~/.config/fcitx5/conf/xim.conf
UseOnTheSpot=True
EOF
```

#### （選用推薦）將 `Caps Lock` 改造成中／英切換鍵
`fcitx5-chewing` 在 Caps Lock 開啟時會強制進入「暫時小寫英文模式」（容易出現半英半注音如 `gjiapˊ`）。建議取消 Caps Lock 原本的大寫鎖定，改映射為 `F13` 並綁定為 Fcitx5 切換鍵（同時保留 `Ctrl + Space`）：
```bash
cat <<'EOF' > ~/.Xmodmap
clear lock
keycode 66 = F13 NoSymbol F13
EOF

mkdir -p ~/.config/autostart
cat <<'EOF' > ~/.config/autostart/capslock-to-im.desktop
[Desktop Entry]
Type=Application
Name=Caps Lock to Input Method Toggle
Comment=Disable Caps Lock uppercase lock and remap to F13 for Fcitx5 Chinese/English toggle
Exec=bash -c "sleep 3 && xmodmap $HOME/.Xmodmap"
Hidden=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF

cat <<'EOF' > ~/.config/fcitx5/config
[Hotkey]
EnumerateWithTriggerKeys=True
EnumerateSkipFirst=False

[Hotkey/TriggerKeys]
0=Control+space
1=F13

[Hotkey/PrevPage]
0=Up
1=Page_Up

[Hotkey/NextPage]
0=Down
1=Page_Down

[Behavior]
ActiveByDefault=False
ResetStateWhenFocusIn=No
ShareInputState=No
PreeditEnabledByDefault=True
ShowInputMethodInformation=True
showInputMethodInformationWhenFocusIn=False
CompactInputMethodInformation=True
ShowFirstInputMethodInformation=True
DefaultPageSize=5
EOF

xmodmap ~/.Xmodmap
fcitx5-remote -r
```

設定 Wine 容器的輸入風格為 `onthespot`（避免組字框固定在視窗左上角；請將 `WINEPREFIX` 改為您的 LINE 容器路徑）：
```bash
WINEPREFIX="$HOME/.local/share/wineprefixes/line" wine-stable reg add \
  "HKEY_CURRENT_USER\\Software\\Wine\\X11 Driver" /v InputStyle /t REG_SZ /d onthespot /f
```
> 設定完成後請**登出並重新登入**讓 `fcitx5` 生效（切換輸入法預設為 `Ctrl + Space`，酷音內按 `Shift` 切換中／英）。

### 2. 修復系統截圖直接 `Ctrl + V` 貼進 Wine LINE
GNOME 內建截圖在 X11 下只會把 `image/png` 放入剪貼簿，導致 Wine 版 LINE 無法直接貼上。本專案附帶的輕量橋接腳本 [`scripts/wine-clipboard-bmp-bridge.py`](scripts/wine-clipboard-bmp-bridge.py) 會在偵測到截圖時自動暫存並同時提供 `text/uri-list`（對應 Windows `CF_HDROP`）、`image/png` 與 `image/bmp`，不需 `sudo` 即可修復 `Ctrl + V` 貼圖：

```bash
mkdir -p ~/.local/bin ~/.config/autostart
cp scripts/wine-clipboard-bmp-bridge.py ~/.local/bin/
chmod +x ~/.local/bin/wine-clipboard-bmp-bridge.py

cat <<'EOF' > ~/.config/autostart/wine-clipboard-bmp-bridge.desktop
[Desktop Entry]
Type=Application
Name=Wine Clipboard BMP Bridge
Comment=Expose text/uri-list, image/png and image/bmp in X11 clipboard for Wine LINE
Exec=/home/$USER/.local/bin/wine-clipboard-bmp-bridge.py
Hidden=false
NoDisplay=true
X-GNOME-Autostart-enabled=true
EOF
sed -i "s|\$USER|$USER|g" ~/.config/autostart/wine-clipboard-bmp-bridge.desktop

# 立即於背景啟動
setsid -f ~/.local/bin/wine-clipboard-bmp-bridge.py </dev/null >/dev/null 2>&1
```

---

## 七、一鍵檢查腳本（安裝完成後驗證）

將以下指令貼進終端機，可一次確認核心、雙顯卡、Wi-Fi、DKMS 與系統錯誤狀態：

```bash
echo "=== Kernel ===" && uname -a
echo "=== GPU (NVIDIA) ===" && nvidia-smi --query-gpu=name,driver_version,temperature.gpu --format=csv
echo "=== PRIME Mode ===" && prime-select query
echo "=== PCI Drivers (GPU & Network) ===" && lspci -nnk | grep -A 3 -E "VGA|3D|Network|Ethernet"
echo "=== DKMS ===" && dkms status
echo "=== Failed Services ===" && systemctl --failed --no-pager
```
