# os.exe MaxPlayers 夹取分析与补丁

## 关键代码块

函数：`FUN_14012E9A0`（`0x14012E9A0`）

```asm
14012E9CB  MOV ECX,[RDX+0x18C]   ; /maxplayers 的值（200）
14012E9D1  CMP ECX,1
14012E9D4  JGE 14012E9DD
14012E9D6  MOV ECX,1             ; 下限 1
14012E9DB  JMP 14012E9E8
14012E9DD  MOV EAX,[R8+0x2C]     ; 任务的 max players（64）
14012E9E1  INC EAX               ; +1，服务器自己占一个槽
14012E9E3  CMP ECX,EAX
14012E9E5  CMOVG ECX,EAX         ; 200 > 65，夹成 65
14012E9E8  TEST RBP,RBP
14012E9EB  JZ 14012E9F3
14012E9ED  MOV [RDX+0x18C],ECX   ; 写回配置
```

等价 C：

```c
int max = config->max_players;              // config + 0x18C
if (max < 1) {
    max = 1;
} else {
    int mission_cap = mission->max_players + 1;  // mission + 0x2C
    if (mission_cap < max) {
        max = mission_cap;
    }
}
config->max_players = max;
```

## 补丁打法

| 项目 | 值 |
|---|---|
| 文件 | `os.exe` |
| 函数 | `FUN_14012E9A0` |
| VA | `0x14012E9E5` |
| 文件偏移 | `0x12DDE5`（.text） |
| 原始字节 | `0F 4F C8`（`CMOVG ECX,EAX`） |
| 补丁字节 | `90 90 90`（NOP ×3） |
| 原始 MD5 | `6529A8FEB8BADC9647FF9FBB974BB0C8` |
| 补丁后 MD5 | `C3F75988C36A06628700F1E31E2AD30C` |

脚本：

```text
python patch_os_maxplayers.py os.exe
```

脚本会按 PE 节表把 VA 换算成文件偏移，校验 `0F 4F C8` 后改成 `90 90 90`，并生成 `os.exe.bak`。

启动：

```text
os.exe --resource-dir "D:\3DM\JOTAC\Game\JO" /game jo /HOST "server.host" /LAN --bots 200 /maxplayers 200
```

## 注意

先试 66、80、100。若仍显示 65 或人数一多就崩，说明会话槽数组或机器人管理器还有一层固定上限，需要继续改结构。
