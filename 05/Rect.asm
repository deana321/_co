// File name: projects/05/Rect.asm
// 功能: 在螢幕左上角畫一個寬16、高R0的黑色矩形
// 對應測試: ComputerRect.tst + Rect.hack
// 用法: 執行前在 R0 放入高度(例如 10)，螢幕左上就會出現黑條
// 原理: 螢幕每列有32個字(512/16)，每寫一格就 addr+=32 跳到下一列，共寫 R0 次
// 注意: 寬16 = 剛好一個16-bit字全黑(-1 = 1111111111111111)

// 若 R0 <= 0 就直接結束，否則 n = R0
@R0
D=M
@END
D;JLE        // R0<=0 不用畫
@n
M=D          // n = R0，剩餘要畫的列數
// addr = SCREEN 起始位址 16384
@SCREEN
D=A          // 注意是 D=A不是D=M，取的是位址本身16384
@addr
M=D          // addr = 16384
(LOOP)
// RAM[addr] = -1 (全黑)
@addr
A=M          // A = addr真正的螢幕位址 (間接定址關鍵!)
M=-1         // *addr = -1 = 黑色
// addr 跳到下一列: addr += 32
@addr
D=M
@32
D=D+A        // D = addr + 32
@addr
M=D          // addr = 下一列位址
// n--，若還沒畫完就繼續
@n
MD=M-1       // n--，同時 D=n 方便判斷
@LOOP
D;JGT        // n>0 繼續畫
(END)
@END
0;JMP        // 停住
