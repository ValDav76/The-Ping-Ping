# Ping Ping debug

## UART DEBUG

First bytes = CMD_ID
Three last bytes = DATA

UART send all CMD every 100 ms

### UART CMD MAP

|  CMD | NAME | Description |  D_2 |  D_1 |  D_0 |
|------|------|-------------|------|------|------|
| 0x00 | PING_PING_ID | ID | 0xAA | 0xBB | 0xCC |
| 0x01 | GET_TIME_US | Get time in us | time_2 | time_1 | time_0 |
| 0x02 | GET_STATUS  | get status | status_reg |



