# os.exe MaxPlayers Clamp Analysis and Patch

## Key Code

Function: `FUN_14012E9A0` (`0x14012E9A0`)

```asm
14012E9CB  MOV ECX,[RDX+0x18C]   ; /maxplayers value (200)
14012E9D1  CMP ECX,1
14012E9D4  JGE 14012E9DD
14012E9D6  MOV ECX,1             ; lower bound
14012E9DB  JMP 14012E9E8
14012E9DD  MOV EAX,[R8+0x2C]     ; mission max players (64)
14012E9E1  INC EAX               ; +1 for the server slot
14012E9E3  CMP ECX,EAX
14012E9E5  CMOVG ECX,EAX         ; 200 > 65, clamp to 65
14012E9E8  TEST RBP,RBP
14012E9EB  JZ 14012E9F3
14012E9ED  MOV [RDX+0x18C],ECX   ; write back to config
```

Equivalent C:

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

## Patch

| Item | Value |
|---|---|
| File | `os.exe` |
| Function | `FUN_14012E9A0` |
| VA | `0x14012E9E5` |
| File offset | `0x12DDE5` (.text) |
| Original bytes | `0F 4F C8` (`CMOVG ECX,EAX`) |
| Patched bytes | `90 90 90` (NOP x3) |
| Original MD5 | `6529A8FEB8BADC9647FF9FBB974BB0C8` |
| Patched MD5 | `C3F75988C36A06628700F1E31E2AD30C` |

Script:

```text
python patch_os_maxplayers.py os.exe
```

The script maps the VA through the PE section table, verifies `0F 4F C8`, replaces it with `90 90 90`, and keeps an `os.exe.bak` backup.

Launch:

```text
os.exe --resource-dir "D:\3DM\JOTAC\Game\JO" /game jo /HOST "server.host" /LAN --bots 200 /maxplayers 200
```

## Note

Test 66, 80, and 100 first. If the count still stops at 65 or the server crashes as players increase, the session slot array or the bot manager has another fixed cap, and further structural changes are required.
