# Cisco ASR1001-X — FlexNetFlow Configuration

อุปกรณ์ edge router หลักของมหาวิทยาลัย ทำหน้าที่ Passive Flow Monitoring สำหรับ traffic ของอาคาร MIIX

## Hardware

| Spec | Value |
|------|-------|
| Model | Cisco ASR1001-X |
| Serial | JAE27240TQ6 |
| Hostname | MUT-Q-SRV-EDGE1 |
| IOS XE | 17.9.08 |
| BGP AS | 55760 |

## Interface Bindings (Production Path)

| Interface | Role | Subnet |
|-----------|------|--------|
| TenGigabitEthernet0/0/0 | KSC 8 Gbps Internet Uplink | xxx.xxx.xxx.xx/30 |
| TenGigabitEthernet0/0/1 | Campus-facing | xxx.xxx.xxx.xx/24 |
| GigabitEthernet0/0/2 | (3BB — out of thesis scope) | — |

## FlexNetFlow Components

1. **flow record NECS-RECORD** — Match: ipv4 dscp, protocol, src/dst addr, transport src/dst port; Collect: counter bytes/packets long, timestamp sys-uptime first/last
2. **flow exporter NECS-EXPORT** — Destination: xxx.xxx.xxx.xx UDP 2055, template-data timeout 60
3. **flow monitor MIIX-MONITOR** — Cache active 60s / inactive 15s, 200K entries
4. **Interface binding** — `ip flow monitor MIIX-MONITOR input` AND `output` บน Te0/0/0 (WAN-only single-chokepoint — final design หลังทดลอง multi-binding ที่ทำให้เกิด counter inflation ดู thesis §4.3.7)

> ⚠️ **Anonymization note:** IP addresses in `flexnetflow-config.txt` are shown as `xxx.xxx.xxx.xx`. Replace with your actual collector IP, ASR-side IP, and uplink IPs before applying to a real device.

## Configuration Files

- `flexnetflow-config.txt` — Reference configuration (`show run | section flow` output, IPs anonymized)

## Verification Commands

### FlexNetFlow Status

```
show flow record NECS-RECORD                       ! flow record definition
show flow exporter NECS-EXPORT                     ! exporter destination + transport
show flow exporter NECS-EXPORT statistics          ! exported flows + errors counter
show flow exporter NECS-EXPORT templates           ! NetFlow v9 template ที่ส่งไปแล้ว
show flow monitor MIIX-MONITOR                     ! monitor + cache config
show flow monitor MIIX-MONITOR statistics          ! cache entries + records added/aged
show flow monitor MIIX-MONITOR cache               ! flows ปัจจุบันใน cache
show flow monitor MIIX-MONITOR cache format table  ! cache แบบตาราง (อ่านง่าย)
show flow interface                                ! interface ไหนผูก flow monitor
show flow interface TenGigE 0/0/0                  ! เฉพาะ interface
```

### Real-time Cache Inspection

```
show flow monitor MIIX-MONITOR cache filter ipv4 source address 192.168.52.0/24
show flow monitor MIIX-MONITOR cache sort highest counter bytes top 10
show flow monitor MIIX-MONITOR cache format csv | redirect bootflash:flow.csv
```

### Interface / Performance

```
show interfaces TenGigabitEthernet 0/0/0          ! status + counters
show interfaces TenGigE 0/0/0 | include rate      ! input/output rate
show platform hardware qfp active datapath utilization summary ! QFP CPU
show platform resources                           ! overall resources
show processes cpu sorted 5min                    ! top CPU processes (control plane)
show memory statistics                            ! memory usage
```

### Configuration Inspection

```
show running-config | section flow                ! แสดง flow record/exporter/monitor
show running-config | section interface TenGig    ! interface config
show running-config | section ntp                 ! NTP servers
show ntp associations                             ! NTP sync status
show clock                                        ! current time
```

### General Health

```
show version                                      ! IOS XE version + uptime
show inventory                                    ! hardware modules + serials
show ip interface brief                           ! summary ของทุก interface
show ip route summary                             ! routing table summary
show logging | last 50                            ! recent log entries
```

## Notes

- FlexNetFlow ทำงานใน hardware QFP — ไม่ใช้ CPU control plane
- Sampling Rate 1:1 (ทุก packet)
- ใช้ทั้ง input + output direction → จับ flow ครบ 2 ทิศทาง
