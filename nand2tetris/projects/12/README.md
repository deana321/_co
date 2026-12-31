# nand2tetris Project 12：Jack 作業系統

本作業要求以 Jack 語言完成 Hack 電腦的基本作業系統函式庫。OS 不提供現代作業系統的程序隔離或檔案系統，而是將 RAM、螢幕、鍵盤與常用資料結構封裝成可被 Jack 應用程式呼叫的 API。

## 一、作業目標

完成下列八個類別的函式，並說明每個模組如何由較低階硬體服務建立較高階的抽象：

| 類別 | 職責 | 主要服務 |
| --- | --- | --- |
| `Math` | 數學函式庫 | 乘法、除法、平方根、最大值、最小值、絕對值 |
| `Memory` | RAM 與堆積管理 | `peek`、`poke`、`alloc`、`deAlloc` |
| `Screen` | 位圖螢幕繪圖 | 像素、線段、矩形、圓形 |
| `Output` | 文字輸出 | 字型點陣圖、游標、字元與整數輸出 |
| `Keyboard` | 鍵盤輸入 | 按鍵讀取、字串輸入、整數輸入 |
| `String` | 可變長度字串 | 字元存取、附加、刪除、整數轉換 |
| `Array` | 陣列配置 | 配置與釋放陣列空間 |
| `Sys` | 系統控制 | 初始化、等待、錯誤顯示、停止執行 |

這些檔案目前是 Project 12 提供的介面骨架；實作完成後，應能通過各資料夾中的測試，並支援 Project 11 的 Jack 應用程式。

## 二、系統所在的軟體階層

```text
Jack 應用程式
      │ 呼叫 OS API
      ▼
Jack OS（本作業）
      │ 編譯為 VM code
      ▼
VM Translator
      │ 轉換為 Hack assembly
      ▼
Assembler
      │ 產生 .hack
      ▼
Hack CPU、RAM、Screen、Keyboard
```

Jack OS 不是獨立的核心程式，而是一組與應用程式一起編譯、連結與執行的類別。它透過固定的函式名稱與資料表示，讓應用程式不必直接處理螢幕 RAM 位址或鍵盤暫存器。

## 三、硬體模型

Hack 電腦使用 16 位元 two's complement 整數，RAM 共 32,768 words：

```text
0                 256          2048                 16384                 24576  32767
├─────────────────┼────────────┼────────────────────┼───────────────────────┼──────┤
│ VM stack / data │ 未保留區   │ heap                │ screen map            │ I/O  │
│                 │            │                    │ RAM[16384..24575]     │鍵盤 │
└─────────────────┴────────────┴────────────────────┴───────────────────────┴──────┘
```

- RAM[24576] 是鍵盤記憶體映射暫存器；`0` 表示目前沒有按鍵。
- 螢幕為 256 欄乘 512 列，共 8192 個 16 位元 words。
- 每個螢幕 word 對應同一列的 16 個水平像素，因此像素 `(x, y)` 的 word 位址為 `16384 + 32*y + x/16`。
- 螢幕中的 bit 值代表像素狀態；`Screen.setColor(true)` 表示黑色，`false` 表示白色。

## 四、模組設計與運作原理

### 4.1 `Memory`：直接存取與堆積配置

`peek(address)` 與 `poke(address, value)` 必須將 Jack 陣列存取映射到實際 RAM 位址。`alloc(size)` 則從 heap 找出一段連續空間並回傳起始位址；`deAlloc` 將不再使用的區塊交還給配置器。

建議使用 free-list：

1. `init` 建立一個涵蓋 heap 的空閒區塊。
2. `alloc` 以 first-fit 搜尋足夠大的區塊。
3. 若區塊過大，切割出使用區與剩餘空閒區。
4. `deAlloc` 將區塊放回 free-list，並合併相鄰空閒區以降低碎片。

配置器必須記錄區塊大小與下一個空閒區塊的位置，且不可覆寫 stack、螢幕映射或鍵盤映射區。

### 4.2 `Math`：以基本運算建立算術函式

Jack 編譯器遇到 `x * y` 與 `x / y` 時，會呼叫 `Math.multiply` 與 `Math.divide`，所以這兩個函式是語言執行所需的基礎服務。

- `multiply`：將乘數逐位檢查，使用 shift-and-add 累加被乘數的倍數。
- `divide`：使用二進位長除法或遞迴 doubling，先處理絕對值，再恢復商的正負號。
- `sqrt`：以二分搜尋或逐位建立結果，找出不大於輸入值的最大整數平方根。
- `abs`、`min`、`max`：直接根據比較結果回傳值。

所有結果都受 16 位元 two's complement 範圍限制；實作時要特別處理負數、除數為零與中間結果溢位。

### 4.3 `Screen`：從像素到圖形

`drawPixel` 先依 `(x, y)` 算出螢幕 word 與 bit，再使用 `Memory.peek/poke` 讀改寫該 bit。黑色應設定位元，白色應清除位元，其他像素不能被破壞。

高階圖形可建立在 `drawPixel` 之上：

- `drawLine`：使用 Bresenham 類型的誤差累加，只需整數加減即可處理不同斜率。
- `drawRectangle`：逐列繪製水平線，形成填滿的矩形。
- `drawCircle`：逐列計算圓的左右交點並填滿掃描線；規格限制半徑 `r <= 181`。
- `clearScreen`：將螢幕映射區的 8192 words 全部設為白色。

### 4.4 `Output`：固定字型文字渲染

螢幕被抽象成 23 列乘 64 欄的文字網格。每個字元使用 8 pixels 寬、11 pixels 高的固定框，字型資料以每列的 bit pattern 儲存在 `charMaps`。

`printChar` 的運作流程是：

1. 取得字元對應的 11 列 bitmap。
2. 將 bitmap 的每一列寫到目前游標位置。
3. 以 `Screen` 函式繪製像素。
4. 將游標向右移動；遇到行尾時處理換行。

`printString` 逐字呼叫 `printChar`，`printInt` 則處理負號與十進位數字。不可列印字元應使用預設的黑色方塊 bitmap。

### 4.5 `Keyboard`：記憶體映射輸入

`keyPressed` 讀取 RAM[24576]。`readChar` 必須先等待按鍵出現，再等待按鍵釋放，避免同一按鍵被重複讀取，最後將字元回顯到 `Output`。

`readLine` 持續讀取字元直到 newline：

- 一般字元附加到 `String` 並回顯。
- backspace 移除最後一個字元並更新畫面。
- newline 結束輸入並回傳字串。

`readInt` 可先使用 `readLine`，再由 `String.intValue` 將十進位字串轉為整數。

### 4.6 `String`：以陣列儲存的物件

字串物件至少需要保存目前長度與最大長度，並配置一個陣列保存字元。`appendChar` 只能在未超過最大長度時增加字元；`eraseLastChar` 只減少長度，不必搬移其他字元。

- `charAt`、`setCharAt` 直接存取字元陣列。
- `intValue` 以 `value = value * 10 + digit` 累積十進位數字。
- `setInt` 反覆取除以 10 的餘數，將數字轉成字元後組成字串，並處理負數。
- `dispose` 必須呼叫 `Memory.deAlloc` 釋放字串使用的記憶體。

### 4.7 `Array`：陣列與記憶體的橋接

`Array.new(size)` 應呼叫 `Memory.alloc(size)` 並回傳陣列基址。Jack 的 `a[i]` 會被編譯成以陣列基址加上索引的 RAM 存取，因此陣列元素可以保存整數或物件參考。

`dispose` 將陣列交給 `Memory.deAlloc`。`Array.new` 是 function，不是 constructor，因為它只是回傳一段配置好的記憶體。

### 4.8 `Sys`：初始化與程式生命週期

`Sys.init` 是 OS 的進入點，應依照相依性初始化各模組，再呼叫使用者程式的 `Main.main`：

```text
Sys.init
  ├─ Memory.init
  ├─ Math.init
  ├─ Screen.init
  ├─ Output.init
  ├─ Keyboard.init
  ├─ Main.main
  └─ Sys.halt
```

`halt` 以無限迴圈停止程式。`wait(duration)` 以忙碌等待提供近似的延遲；因 Hack 沒有硬體計時器，延遲精確度會受模擬器與指令執行速度影響。`error(errorCode)` 使用 `Output` 顯示 `ERR<errorCode>`，再停止執行。

## 五、測試要求

每個模組都應先單獨測試，再進行整合測試：

| 測試資料夾 | 驗證內容 |
| --- | --- |
| `MathTest` | 算術運算與邊界值 |
| `MemoryTest` | RAM 存取、配置與回收 |
| `MemoryTest/MemoryDiag` | 較完整的 heap 診斷 |
| `ArrayTest` | 陣列配置、存取與釋放 |
| `ScreenTest` | 像素、線、矩形、圓形與清畫面 |
| `OutputTest` | 字型、游標與文字輸出 |
| `KeyboardTest` | 按鍵、字串與整數輸入 |
| `StringTest` | 字串操作與數字轉換 |
| `SysTest` | 初始化、等待、錯誤與停止 |

建議的驗證順序如下：

1. 先用 Jack Compiler 將待測 `.jack` 檔編譯成 `.vm`。
2. 使用 VM Emulator 執行單一模組測試；測試所需但尚未完成的 OS 類別，可暫時使用工具提供的 OS 函式庫。
3. 以 `.tst` 執行測試，並將輸出與 `.cmp` 比對。
4. 八個類別都完成後，將它們與 Project 11 的應用程式一起轉譯，在 CPU Emulator 執行整合測試。

## 六、完成標準

- 八個 `.jack` 類別的所有公開函式都已實作。
- 不直接修改測試程式或 `.cmp` 期望結果。
- `Memory` 不會覆寫 stack、螢幕與鍵盤映射區。
- 圖形函式能正確處理螢幕邊界與不同方向的線段。
- 輸入函式能處理按鍵釋放、換行與退格。
- 各單元測試通過，並以 Project 11 應用程式完成至少一次整合測試。

## 七、參考資料

- [nand2tetris Project 12：Operating System](https://www.nand2tetris.org/project/12)
- [課程參考 GitHub：co/nand2tetris/12](https://github.com/ccc115a/co/tree/main/nand2tetris/12)
- [The Elements of Computing Systems](https://www.nand2tetris.org/)
- [nand2tetris 官方網站](https://www.nand2tetris.org/)
