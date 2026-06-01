# HP Switches — Distribution & Core

HP A5500 (Distribution ของอาคาร MIIX) และ HP 7506 (Core ของมหาวิทยาลัย) — Layer 2 + Layer 3 switching

## Hardware

| Spec | HP A5500 | HP 7506 |
|------|----------|---------|
| Role | Distribution Switch ของอาคาร MIIX | Campus Core Switch |
| OS | Comware OS 5.20.99 Release 5206 | Comware OS |
| Hostname | `B_Building-FL1` | (university-managed) |
| Position | NOC Room (อาคาร MIIX, ชั้น 2) | NOC Room Q Building |

## VLAN Mapping (อาคาร MIIX)

| VLAN | ห้อง | Subnet (anonymized) |
|------|------|---------------------|
| 1311 | Indoor + Outdoor (PLC) | 192.168.52.64/27 |
| 1312 | PLC + 3D Printing | 192.168.52.32/27 |
| 1313 | Robotic Lab | 192.168.52.96/28 |
| 1314 | Indoor + Outdoor Workshop | 192.168.52.0/27 |
| 1315 | Staff Room | 192.168.52.112/28 |
| 1321 | Student Project Room | 192.168.52.128/27 |
| 1322 | Innovation Room | 192.168.52.160/27 |
| 1323 | MUT Satellite Center | 192.168.52.192/27 |
| 1324 | Office 1-2-3 | 192.168.52.224/27 |
| 1325 | Air Control | 192.168.52.104/29 |
| 1331 | Electronic Lab 1-2 | 192.168.53.0/26 |
| 1332 | Micro Lab | 192.168.53.128/25 |
| 1333 | Electronic Lab 3 | 192.168.53.64/26 |
| 1341 | Teacher Room | 192.168.54.0/25 |
| 1399 | L3-Building-MIIX (uplink) | 172.16.13.2/24 |

Wireless VLANs (Ruckus): 410, 411, 420, 430
Management VLANs: 4000, 4001, 4050

## Notes

- **NetFlow ไม่ได้ตั้งบน HP switches** — Passive monitoring เกิดที่ ASR1001-X (edge router)
- HP switches ทำหน้าที่ L2 switching ภายใน VLAN และ L3 routing ระหว่าง VLAN
- Layer 2 broadcast/multicast storm ภายใน VLAN จะไม่ปรากฏใน NetFlow → ต้องใช้ SNMP/sFlow ที่ HP switch ถ้าต้องการตรวจ (ดู Future Work ในเล่ม §4.3.6)
- ACL 2001 (Prevent-Access-CoreSw) บน A5500 ป้องกันการเข้าถึง core switch จาก MIIX subnets

## Verification Commands (Comware CLI)

### Basic Info

```
display version                              ! ดู software version + uptime
display device                               ! ดูข้อมูล chassis / module
display current-configuration                ! แสดง running config ทั้งหมด
display current-configuration | include hostname
```

### VLAN Inspection

```
display vlan brief                           ! สรุปทุก VLAN
display vlan all                             ! VLAN พร้อม port assignment
display vlan 1311                            ! VLAN เดียวเฉพาะ
display vlan 1311 to 1341                    ! ช่วง VLAN ของ MIIX
display interface Vlan-interface 1311        ! Layer 3 interface ของ VLAN
display current-configuration interface Vlan-interface 1311
```

### Interface / Trunk / LACP

```
display interface brief                      ! สรุป status ทุก interface
display interface Bridge-Aggregation1        ! Aggregation interface (uplink)
display link-aggregation summary             ! สรุป LACP groups
display link-aggregation verbose Bridge-Aggregation 1
display port trunk                           ! port ที่เป็น trunk + permit VLAN
display interface GigabitEthernet 1/0/1      ! ดู status + counter
display interface counters                   ! สรุป counter ของทุก port
```

### ACL Inspection

```
display acl 2001                             ! ACL Prevent-Access-CoreSw
display acl all                              ! ACL ทั้งหมด
display packet-filter interface              ! ACL ที่ apply กับแต่ละ interface
```

### MAC / ARP

```
display mac-address                          ! ทั้ง MAC table
display mac-address count                    ! จำนวน MAC entries
display mac-address vlan 1332                ! MAC ใน VLAN เดียว (เช่น Micro Lab)
display arp                                  ! ARP table
display arp vlan 1311                        ! ARP เฉพาะ VLAN
```

### Routing

```
display ip routing-table                     ! Routing table
display ip routing-table protocol static     ! เฉพาะ static route
display ip interface brief                   ! IP per interface
```

### Health / Stats

```
display cpu-usage                            ! CPU usage
display memory                               ! RAM usage
display logbuffer                            ! recent log entries
display device temperature all               ! temperature sensors
display interface ten-gigabitethernet 1/0/1 ! detail + drops + errors per interface
```

### Useful Filters

```
display vlan brief | include 13              ! VLAN ที่ขึ้นต้นด้วย 13 (MIIX range)
display mac-address | count                  ! นับจำนวน MAC entries
display current-configuration | begin acl 2001
display logbuffer | include link             ! log เกี่ยวกับ link up/down
```

### Save Configuration

```
save                                         ! บันทึก running-config เป็น startup
display saved-configuration                  ! ดู startup config
```

## Out of scope

การกำหนดค่า HP switches ทั้งหมดอยู่นอกขอบเขตของโครงงาน (เป็น production network ที่มีอยู่แล้ว) เอกสารนี้บันทึกเฉพาะข้อมูลที่จำเป็นต่อการอ้างอิงในระบบ monitoring และ verification commands ที่ใช้ตรวจสอบสถานะของอุปกรณ์
