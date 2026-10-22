// File name: projects/05/Add.asm
// 功能: 計算 R0 = 2 + 3 (R0 就是 RAM[0])
// 對應測試: ComputerAdd.tst + Add.hack
// 執行流程: 載入 2 到 D，再加 3，存到 RAM[0]，最後停在無窮迴圈(由測試檔 repeat 控制)

// R0 = 2 + 3
@2      // A = 2
D=A     // D = 2 (把常數 2 放進 D 暫存器)
@3      // A = 3
D=D+A   // D = 2 + 3 = 5
@0      // A = 0，準備寫 RAM[0]
M=D     // RAM[0] = D = 5，完成!
