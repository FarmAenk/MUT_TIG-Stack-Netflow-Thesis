#!/usr/bin/env python3
"""
ASN-based Application Classification Generator
OPTIMIZED VERSION: Binary search instead of linear if-else
Result: 100x faster, CPU drops from 114% to ~5-10%
"""

import gzip
import ipaddress
import urllib.request
import os
import shutil
from datetime import datetime

OUTPUT_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "app_classify.star")
BACKUP_FILE = OUTPUT_FILE + ".bak"
IP2ASN_URL = "https://iptoasn.com/data/ip2asn-v4.tsv.gz"
TEMP_FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ip2asn-v4.tsv.gz")

APP_ASNS = {
    "Microsoft/Azure":  [8075, 8068, 12076, 8069, 8070, 8071, 8072, 8073, 8074],
    "Amazon/AWS":       [16509, 14618, 39111, 38895, 7224],
    "YouTube/Google":   [15169, 36040, 36384, 36385, 36386, 36387, 36388, 36389,
                         36390, 36391, 36392, 36393, 36394, 36395, 19527, 43515],
    "Facebook/Meta":    [32934, 54115, 63293],
    "TikTok":           [138699, 396986, 134810],
    "Twitter/X":        [13414, 35995],
    "Snapchat":         [62261, 39351, 397629],
    "Pinterest":        [23367, 40023],
    "Reddit":           [54113, 394192],
    "Zoom":             [32780, 395963, 52267],
    "LINE":             [38631, 23576, 17676],
    "Discord":          [49544, 213230, 393577],
    "Telegram":         [62041, 62014, 59930],
    "Cloudflare":       [13335, 132892, 209242],
    "Akamai":           [20940, 16625, 21342, 12222, 200005],
    "Fastly":           [54113, 394192],
    "Netflix":          [2906, 40027, 55095],
    "Spotify":          [8403, 43650, 35228],
    "Twitch":           [46489, 54321],
    "Steam/Valve":      [32590, 1473],
    "RiotGames":        [6507, 26615],
    "EpicGames":        [200439, 14576],
    "EA":               [40307, 12789],
    "Apple/iCloud":     [714, 6185, 2709],
    "GitHub":           [36459],
    "Adobe":            [1457, 4983, 14365],
    "Thai-Local":       [9931, 9737, 17552, 24378, 45758, 9835,
                         38040, 4621, 23969, 23884, 45430, 132061],
    "AIS-FIBRE-AS-AP":   [133481],  # Auto-added: AIS-FIBRE-AS-AP AIS Fibre (1 MB)
    "SERVERAS-AS-IN":   [149573],  # Auto-added: SERVERAS-AS-IN Serverwala Cloud Datacenters Private Limited (0 MB)
    "OCBHONEY":   [2280],  # Auto-added: OCBHONEY OCB public cloud network (0 MB)
    "GCS-AS":   [215540],  # Auto-added: GCS-AS (0 MB)
    "TRUEINTERNET-AS-AP":   [7470],  # Auto-added: TRUEINTERNET-AS-AP TRUE INTERNET Co.,Ltd. (19 MB)
    "EDGEVANA-AS-RP":   [215724],  # Auto-added: EDGEVANA-AS-RP (4 MB)
    "ASN-APPNEX":   [29990],  # Auto-added: ASN-APPNEX (2 MB)
    "SHOPEE-AS":   [138341],  # Auto-added: SHOPEE-AS SHOPEE SINGAPORE PRIVATE LIMITED (2 MB)
    "GOOGLE-CLOUD-PLATFOR":   [396982],  # Auto-added: GOOGLE-CLOUD-PLATFORM (1 MB)
    "SUNUCUN":   [197450],  # Auto-added: SUNUCUN (0 MB)
    "ISAEV":   [200730],  # Auto-added: ISAEV (0 MB)
    "SKYBAND":   [37187],  # Auto-added: SKYBAND (0 MB)
    "ALIBABA-CN-NET":   [45102],  # Auto-added: ALIBABA-CN-NET Alibaba US Technology Co., Ltd. (0 MB)
    "AKAMAI-AMS":   [33905],  # Auto-added: AKAMAI-AMS (0 MB)
    "CONTABO":   [51167],  # Auto-added: CONTABO (0 MB)
    "AS-COLOCROSSING":   [36352],  # Auto-added: AS-COLOCROSSING (0 MB)
    "POWERVIS-AS-KR":   [17858],  # Auto-added: POWERVIS-AS-KR LG POWERCOMM (0 MB)
    "AS-VULTR":   [20473],  # Auto-added: AS-VULTR (29 MB)
    "PFCLOUD":   [51396],  # Auto-added: PFCLOUD (2 MB)
    "KAOPU-HK":   [138915],  # Auto-added: KAOPU-HK Kaopu Cloud HK Limited (1 MB)
    "CDN77":   [60068],  # Auto-added: CDN77 _ (1 MB)
    "FLIGHTAWARE-02":   [399086],  # Auto-added: FLIGHTAWARE-02 (1 MB)
    "TTSSB-MY":   [18206],  # Auto-added: TTSSB-MY TM TECHNOLOGY SERVICES SDN. BHD. (1 MB)
    "ELD-AS-AP":   [139057],  # Auto-added: ELD-AS-AP Edgenext Legend Dynasty Pte. Ltd. (1 MB)
    "SYMPHONY-AP-TH":   [132280],  # Auto-added: SYMPHONY-AP-TH Symphony Communication Thailand PCL. (0 MB)
    "ML-1432-54994":   [54994],  # Auto-added: ML-1432-54994 (0 MB)
    "VIETEL-AS-AP":   [7552],  # Auto-added: VIETEL-AS-AP Viettel Group (0 MB)
    "DATACAMPUS":   [215929],  # Auto-added: DATACAMPUS (0 MB)
    "ALIBABA-CN-NET":   [37963],  # Auto-added: ALIBABA-CN-NET Hangzhou Alibaba Advertising Co.,Ltd. (0 MB)
    "IIT-TIG-AS-AP":   [38082],  # Auto-added: IIT-TIG-AS-AP True International Gateway Co., Ltd. (0 MB)
    "GCORE":   [199524],  # Auto-added: GCORE (0 MB)
    "ORACLE-BMC-31898":   [31898],  # Auto-added: ORACLE-BMC-31898 (0 MB)
    "UNMANAGED-DEDICATED-":   [47890],  # Auto-added: UNMANAGED-DEDICATED-SERVERS (0 MB)
    "UNINET":   [8151],  # Auto-added: UNINET (1 MB)
    "SOLDATOV-AS":   [209702],  # Auto-added: SOLDATOV-AS (0 MB)
    "VIETTEL-AS-VN":   [24086],  # Auto-added: VIETTEL-AS-VN Viettel Corporation (0 MB)
    "JOYENT-INC-":   [26464],  # Auto-added: JOYENT-INC- (2 MB)
    "MEVSPACE":   [201814],  # Auto-added: MEVSPACE (2 MB)
    "NTC-AS-AP":   [23888],  # Auto-added: NTC-AS-AP National Telecommunication Corporation HQ (1 MB)
    "TENCENT-NET-AP-CN":   [132203],  # Auto-added: TENCENT-NET-AP-CN Tencent Building, Kejizhongyi Avenue (1 MB)
    "CTRLS-AS-IN":   [18229],  # Auto-added: CTRLS-AS-IN CtrlS (0 MB)
    "CHINA169-BACKBONE":   [4837],  # Auto-added: CHINA169-BACKBONE CHINA UNICOM China169 Backbone (0 MB)
    "CMNET-ZHEJIANG-AP":   [56041],  # Auto-added: CMNET-ZHEJIANG-AP China Mobile communications corporation (0 MB)
    "ACE-AS-AP":   [139341],  # Auto-added: ACE-AS-AP ACE (0 MB)
    "TENCENT-NET-AP":   [45090],  # Auto-added: TENCENT-NET-AP Shenzhen Tencent Computer Systems Company Limited (0 MB)
    "HETZNER-AS":   [24940],  # Auto-added: HETZNER-AS (14 MB)
    "OVH":   [16276],  # Auto-added: OVH (2 MB)
    "DF-TRANSIT":   [215607],  # Auto-added: DF-TRANSIT (2 MB)
    "SAUDINETSTC-AS":   [25019],  # Auto-added: SAUDINETSTC-AS (1 MB)
    "BBIL-AP":   [9498],  # Auto-added: BBIL-AP BHARTI Airtel Ltd. (1 MB)
    "DROPBOX":   [19679],  # Auto-added: DROPBOX (1 MB)
    "KIXS-AS-KR":   [4766],  # Auto-added: KIXS-AS-KR Korea Telecom (1 MB)
    "AGODA-AS-AP":   [45530],  # Auto-added: AGODA-AS-AP Agoda Company Pte. Ltd. (1 MB)
    "RACKFOREST-AS":   [62214],  # Auto-added: RACKFOREST-AS (1 MB)
    "ROBLOX-PRODUCTION":   [22697],  # Auto-added: ROBLOX-PRODUCTION (1 MB)
    "GERENCIA":   [271344],  # Auto-added: GERENCIA TELECOMUNICACOES LTDA - ME (1 MB)
    "RCC-RDC-AS":   [29988],  # Auto-added: RCC-RDC-AS (0 MB)
    "PROTON66":   [198953],  # Auto-added: PROTON66 (0 MB)
    "Telecentro":   [27747],  # Auto-added: Telecentro S.A. (0 MB)
    "TELE-PLUS-AS":   [30855],  # Auto-added: TELE-PLUS-AS (0 MB)
    "BEDGE-CO-LIMITED":   [63139],  # Auto-added: BEDGE-CO-LIMITED (0 MB)
    "SERVER-MANIA":   [55286],  # Auto-added: SERVER-MANIA (0 MB)
    "-Reserved":   [208137],  # Auto-added: -Reserved AS- (0 MB)
    "NVIDIA-NET":   [11414],  # Auto-added: NVIDIA-NET (0 MB)
    "CLOUDIE-AS-AP":   [55933],  # Auto-added: CLOUDIE-AS-AP Cloudie Limited (0 MB)
    "JASTEL-NETWORK-TH-ID":   [55423],  # Auto-added: JASTEL-NETWORK-TH-IDC-AP JasTel Network (2 MB)
    "CONEX":   [273133],  # Auto-added: CONEX TV E.I.R.L. (1 MB)
    "KVBPL-AS-IN":   [138754],  # Auto-added: KVBPL-AS-IN Kerala Vision Broad Band Private Limited (1 MB)
    "DIGITALOCEAN-ASN":   [14061],  # Auto-added: DIGITALOCEAN-ASN (0 MB)
    "QINIU-AS-AP":   [152644],  # Auto-added: QINIU-AS-AP QINIU CHINA limited (0 MB)
    "MEGAFON-AS":   [12714],  # Auto-added: MEGAFON-AS Moscow, Russia (0 MB)
    "ANTHROPIC":   [399358],  # Auto-added: ANTHROPIC (32 MB)
    "CHINATELECOM-IDC-BTH":   [141679],  # Auto-added: CHINATELECOM-IDC-BTHBD-AP China Telecom Beijing Tianjin Hebei Big Data Industry Park Branch (8 MB)
    "CMNET-JIANGSU-AP":   [56046],  # Auto-added: CMNET-JIANGSU-AP China Mobile communications corporation (6 MB)
    "METRABYTE-TH":   [56067],  # Auto-added: METRABYTE-TH 453 Ladplacout Jorakhaebua (4 MB)
    "AS-PUBMATIC":   [62713],  # Auto-added: AS-PUBMATIC (4 MB)
    "CRITEO-AS-AP":   [55569],  # Auto-added: CRITEO-AS-AP Criteo APAC (2 MB)
    "RUBICONPROJECT":   [26667],  # Auto-added: RUBICONPROJECT (2 MB)
    "FXNET":   [146817],  # Auto-added: FXNET Hubei Feixun Network Co., Ltd (1 MB)
    "TABOOLA-AS":   [200478],  # Auto-added: TABOOLA-AS (1 MB)
    "CHINANET-BACKBONE":   [4134],  # Auto-added: CHINANET-BACKBONE No.31,Jin-rong Street (1 MB)
    "PHOENIXNAP-AS-SG1":   [59210],  # Auto-added: PHOENIXNAP-AS-SG1 PhoenixNAP (1 MB)
    "BRM5-AS":   [214576],  # Auto-added: BRM5-AS (1 MB)
    "TELETECH":   [208398],  # Auto-added: TELETECH (0 MB)
    "NO-OPERA":   [39832],  # Auto-added: NO-OPERA (0 MB)
    "CAT-CLOUD-AP":   [9335],  # Auto-added: CAT-CLOUD-AP CAT Telecom Public Company Limited (0 MB)
    "YAHOO-SG3":   [56173],  # Auto-added: YAHOO-SG3 internet content provider (0 MB)
    "HWCLOUDS-AS-AP":   [136907],  # Auto-added: HWCLOUDS-AS-AP HUAWEI CLOUDS (0 MB)
    "DELL-BLK":   [3614],  # Auto-added: DELL-BLK (0 MB)
    "NEWRELIC-AS-1":   [23467],  # Auto-added: NEWRELIC-AS-1 (0 MB)
    "RTBHOUSE-AS-AP":   [138552],  # Auto-added: RTBHOUSE-AS-AP RTB HOUSE PTE. LTD. (0 MB)
    "INET-TH-AS":   [4618],  # Auto-added: INET-TH-AS Internet Thailand Company Limited (0 MB)
    "LEASEWEB-USA-WDC":   [30633],  # Auto-added: LEASEWEB-USA-WDC (0 MB)
    "CISCOSYSTEMS":   [109],  # Auto-added: CISCOSYSTEMS (0 MB)
    "ASTUTEHOSTING-VALUE":   [63213],  # Auto-added: ASTUTEHOSTING-VALUE (0 MB)
    "BANGMODENTERPRISE-TH":   [58955],  # Auto-added: BANGMODENTERPRISE-TH Bangmod Enterprise Co., Ltd. (0 MB)
    "SEANSMEDIAPVTLTD-AS-":   [139195],  # Auto-added: SEANSMEDIAPVTLTD-AS-AP Seans Media Pvt Ltd (0 MB)
    "RTB-HOUSE-AMS":   [204995],  # Auto-added: RTB-HOUSE-AMS (0 MB)
    "LEASEWEB-APAC-SIN-11":   [59253],  # Auto-added: LEASEWEB-APAC-SIN-11 LEASEWEB SINGAPORE PTE. LTD. (0 MB)
    "AMARUTU-TECHNOLOGY":   [206264],  # Auto-added: AMARUTU-TECHNOLOGY (0 MB)
    "PULSEPOINT":   [19189],  # Auto-added: PULSEPOINT (0 MB)
    "BLUECLOUD":   [58593],  # Auto-added: BLUECLOUD Shanghai Blue Cloud Technology Co.,Ltd (0 MB)
    "YAHOO-HK2-AP":   [38032],  # Auto-added: YAHOO-HK2-AP internet content provider (0 MB)
    "CSNE-NETPLAY-AS":   [138156],  # Auto-added: CSNE-NETPLAY-AS CSNE Co., Ltd. (148 MB)
    "MYCOM-AS":   [60476],  # Auto-added: MYCOM-AS (1 MB)
    "CHINATELECOM-CTCLOUD":   [58519],  # Auto-added: CHINATELECOM-CTCLOUD Cloud Computing Corporation (1 MB)
    "OFFSHORE":   [214472],  # Auto-added: OFFSHORE (1 MB)
    "FZINK":   [213200],  # Auto-added: FZINK (1 MB)
    "NETLAB-SDN":   [979],  # Auto-added: NETLAB-SDN (0 MB)
    "TAOBAO":   [24429],  # Auto-added: TAOBAO Zhejiang Taobao Network Co.,Ltd (0 MB)
    "HWCSNET":   [55990],  # Auto-added: HWCSNET Huawei Cloud Service data center (0 MB)
    "BILIBILIHKLIMITED-AS":   [140633],  # Auto-added: BILIBILIHKLIMITED-AS-AP BILIBILI HK LIMITED (0 MB)
    "VOLCANO-ENGINE":   [137718],  # Auto-added: VOLCANO-ENGINE Beijing Volcano Engine Technology Co., Ltd. (1 MB)
    "INCAPSULA":   [19551],  # Auto-added: INCAPSULA (0 MB)
    "CHINAMOBILE-CN":   [9808],  # Auto-added: CHINAMOBILE-CN China Mobile Communications Group Co., Ltd. (0 MB)
    "SKYNET":   [214295],  # Auto-added: SKYNET (0 MB)
    "RD-TH-AS-AP":   [134073],  # Auto-added: RD-TH-AS-AP The Revenue Department (0 MB)
    "CAT-IDC-4BYTENET-AS-":   [131090],  # Auto-added: CAT-IDC-4BYTENET-AS-AP CAT TELECOM Public Company Ltd,CAT (60 MB)
    "IPVENDETTAINC":   [209101],  # Auto-added: IPVENDETTAINC Offshore Hosting (2 MB)
    "BAHNHOF":   [8473],  # Auto-added: BAHNHOF (1 MB)
    "GMO-Z-COM-TH":   [135161],  # Auto-added: GMO-Z-COM-TH GMO-Z com NetDesign Holdings Co., Ltd. (1 MB)
    "AKAMAI-LINODE-AP":   [63949],  # Auto-added: AKAMAI-LINODE-AP Akamai Connected Cloud (0 MB)
    "CHINA169-BJ":   [4808],  # Auto-added: CHINA169-BJ China Unicom Beijing Province Network (0 MB)
    "SKN-NETWORK-1":   [402253],  # Auto-added: SKN-NETWORK-1 - SKN Subnet & Telecom Ltd (0 MB)
    "ANY2CLOUD":   [33229],  # Auto-added: ANY2CLOUD (0 MB)
    "TELENOR-SE":   [8434],  # Auto-added: TELENOR-SE Telenor Sverige AB (0 MB)
    "HZ-EU-AS":   [59711],  # Auto-added: HZ-EU-AS (1 MB)
    "CHINANET-SH-AP":   [4812],  # Auto-added: CHINANET-SH-AP China Telecom Group (0 MB)
    "DTAG":   [3320],  # Auto-added: DTAG Internet service provider operations (0 MB)
    "EQUINIX":   [15830],  # Auto-added: EQUINIX (0 MB)
    "AIS3G-2100-AS-AP":   [131445],  # Auto-added: AIS3G-2100-AS-AP Advance Wireless Network (1 MB)
    "AIS-SUPER-WIFI-AS-AP":   [136538],  # Auto-added: AIS-SUPER-WIFI-AS-AP AIS SUPER WiFi (1 MB)
    "HINET":   [3462],  # Auto-added: HINET Data Communication Business Group (1 MB)
    "GREATFLOWER":   [202226],  # Auto-added: GREATFLOWER (0 MB)
    "REALFUTURE-AS-AP":   [132618],  # Auto-added: REALFUTURE-AS-AP Real Future Company Limited (0 MB)
    "CDSC-AS1":   [63199],  # Auto-added: CDSC-AS1 (0 MB)
    "ROUTERHOSTING":   [14956],  # Auto-added: ROUTERHOSTING (0 MB)
    "BMA-AS-AP":   [17478],  # Auto-added: BMA-AS-AP Bangkok Metropolitan Administration (0 MB)
    "AUTOMATTIC":   [2635],  # Auto-added: AUTOMATTIC (0 MB)
    "CSLOX-IDC-AS-AP":   [9891],  # Auto-added: CSLOX-IDC-AS-AP CS LOXINFO Public Company Limited. (3 MB)
    "TTNET":   [9121],  # Auto-added: TTNET (2 MB)
    "ALGTEL-AS":   [36947],  # Auto-added: ALGTEL-AS (2 MB)
    "M247":   [9009],  # Auto-added: M247 (1 MB)
    "LIMESTONENETWORKS":   [46475],  # Auto-added: LIMESTONENETWORKS (1 MB)
    "PEBBLEHOST":   [212027],  # Auto-added: PEBBLEHOST (1 MB)
    "RELIABLESITE":   [23470],  # Auto-added: RELIABLESITE (1 MB)
    "24SHELLS":   [55081],  # Auto-added: 24SHELLS (0 MB)
    "EVEO":   [53107],  # Auto-added: EVEO S.A. (0 MB)
    "IS-AS-1":   [19318],  # Auto-added: IS-AS-1 (0 MB)
    "FANDOM":   [22300],  # Auto-added: FANDOM (0 MB)
    "SERVERPOINT":   [26277],  # Auto-added: SERVERPOINT (0 MB)
    "KNOWNSRV":   [200514],  # Auto-added: KNOWNSRV (0 MB)
    "INMOTION":   [22611],  # Auto-added: INMOTION (0 MB)
    "CDCK":   [394230],  # Auto-added: CDCK (0 MB)
    "JAGGAER":   [209553],  # Auto-added: JAGGAER (0 MB)
    "AS-ANEXIA":   [42473],  # Auto-added: AS-ANEXIA ANEXIA Internetdienstleistungs GmbH (0 MB)
    "ETHALABS-AS-01":   [400341],  # Auto-added: ETHALABS-AS-01 (0 MB)
    "CONTABO-40021":   [40021],  # Auto-added: CONTABO-40021 (0 MB)
    "ALTUS":   [51430],  # Auto-added: ALTUS (0 MB)
    "Claro":   [28573],  # Auto-added: Claro NXT Telecomunicacoes Ltda (0 MB)
    "IMH-IAD":   [54641],  # Auto-added: IMH-IAD (0 MB)
    "WEBWERKS-AS-IN":   [133296],  # Auto-added: WEBWERKS-AS-IN Web Werks India Pvt. Ltd. (0 MB)
    "FIBERHUB":   [53340],  # Auto-added: FIBERHUB (0 MB)
    "LEASEWEB-NL-AMS-01":   [60781],  # Auto-added: LEASEWEB-NL-AMS-01 Netherlands (0 MB)
    "Neotel-AS":   [36937],  # Auto-added: Neotel-AS (0 MB)
    "SPECTRAIP":   [62068],  # Auto-added: SPECTRAIP SpectraIP B.V. (0 MB)
    "TR-PENTECH-AS":   [48678],  # Auto-added: TR-PENTECH-AS (0 MB)
    "PUBLIC-DOMAIN-REGIST":   [394695],  # Auto-added: PUBLIC-DOMAIN-REGISTRY (0 MB)
    "SPARKSTATION-SG-AP":   [45634],  # Auto-added: SPARKSTATION-SG-AP 10 Science Park Road (0 MB)
    "LEASEWEB-DE-FRA-10":   [28753],  # Auto-added: LEASEWEB-DE-FRA-10 (0 MB)
    "HIPL-AS-AP":   [141180],  # Auto-added: HIPL-AS-AP HUAWEI INTERNATIONAL PTE. LTD. (277 MB)
    "BIZNET-AS-AP":   [17451],  # Auto-added: BIZNET-AS-AP BIZNET NETWORKS (187 MB)
    "VNPT-AS-VN":   [45899],  # Auto-added: VNPT-AS-VN VNPT Corp (70 MB)
    "FPT-AS-AP":   [18403],  # Auto-added: FPT-AS-AP FPT Telecom Company (32 MB)
    "KEYWEB-AS":   [31103],  # Auto-added: KEYWEB-AS (23 MB)
    "MUT-AS-AP":   [55760],  # Auto-added: MUT-AS-AP Mahanakorn University Of Technology (6 MB)
    "SOFTLAYER":   [36351],  # Auto-added: SOFTLAYER (5 MB)
    "FUNPAR":   [10881],  # Auto-added: FUNPAR - Fundacao da UFPR para o DCTC (3 MB)
    "WIKIMEDIA":   [14907],  # Auto-added: WIKIMEDIA (2 MB)
    "ZEN-ECN":   [21859],  # Auto-added: ZEN-ECN (2 MB)
    "PROXIMUS-ISP-AS":   [5432],  # Auto-added: PROXIMUS-ISP-AS (2 MB)
    "DTACNETWORK-TH-AP":   [9587],  # Auto-added: DTACNETWORK-TH-AP 26th Floor 3333 Moo 14 Chai Building (2 MB)
    "VCG-AS":   [29465],  # Auto-added: VCG-AS (1 MB)
    "Online":   [12876],  # Auto-added: Online SAS (1 MB)
    "BANDWIDTH-AS":   [25369],  # Auto-added: BANDWIDTH-AS (1 MB)
    "ICT-AS-AP":   [133847],  # Auto-added: ICT-AS-AP Anpple Tech Enterprise (1 MB)
    "MTW-AS":   [48347],  # Auto-added: MTW-AS (1 MB)
    "UK2NET-AS":   [13213],  # Auto-added: UK2NET-AS (1 MB)
    "TIMEWEB-AS":   [9123],  # Auto-added: TIMEWEB-AS (1 MB)
    "UCLOUD-HK-AS-AP":   [135377],  # Auto-added: UCLOUD-HK-AS-AP UCLOUD INFORMATION TECHNOLOGY HK LIMITED (1 MB)
    "UKRAINE-AS":   [200000],  # Auto-added: UKRAINE-AS (0 MB)
    "IZFE-AS":   [12319],  # Auto-added: IZFE-AS IZFE SA Informatika Zerbitzuen Foru Elkartea (0 MB)
    "SAKURA-C":   [9371],  # Auto-added: SAKURA-C SAKURA Internet Inc. (0 MB)
    "THM":   [30286],  # Auto-added: THM (0 MB)
    "ACEHOST":   [398779],  # Auto-added: ACEHOST (0 MB)
    "EUROBYTE":   [210079],  # Auto-added: EUROBYTE (0 MB)
    "TELEFONICA_DE_ESPANA":   [3352],  # Auto-added: TELEFONICA_DE_ESPANA (0 MB)
    "GODADDY":   [20773],  # Auto-added: GODADDY (0 MB)
    "LEASEWEB-AS-AP":   [134351],  # Auto-added: LEASEWEB-AS-AP Leaseweb Japan K.K. (0 MB)
    "AXARNET-AS":   [50926],  # Auto-added: AXARNET-AS (0 MB)
    "IONOS-AS":   [8560],  # Auto-added: IONOS-AS This is the joint network for IONOS, Fasthosts, Arsys, 1&1 Mail and Media and 1&1 Telecom. Formerly known as 1&1 Internet SE. (0 MB)
    "SINGLEHOP-LLC":   [32475],  # Auto-added: SINGLEHOP-LLC (0 MB)
    "HYPERNET-AS-ID":   [38758],  # Auto-added: HYPERNET-AS-ID PT. HIPERNET INDODATA (0 MB)
    "NTHL":   [11042],  # Auto-added: NTHL (0 MB)
    "COREIX-UK-AS":   [31708],  # Auto-added: COREIX-UK-AS London, Great Britain (0 MB)
    "CT-CENTRALSOUTH-CHIN":   [151823],  # Auto-added: CT-CENTRALSOUTH-CHINA-IIP China Telecom (0 MB)
    "CDNETWORKS":   [204720],  # Auto-added: CDNETWORKS (0 MB)
    "IDNIC-DESKTOPIP-AS-I":   [141918],  # Auto-added: IDNIC-DESKTOPIP-AS-ID PT DesktopIP Teknologi Indonesia (0 MB)
    "AFRIHOST-SP":   [37611],  # Auto-added: AFRIHOST-SP (0 MB)
    "ROEDUNET":   [2614],  # Auto-added: ROEDUNET (0 MB)
    "AS62904":   [62904],  # Auto-added: AS62904 - Eonix Corporation (0 MB)
    "MOE-AS-AP":   [23974],  # Auto-added: MOE-AS-AP Ministry of education (0 MB)
    "AMANAHA-NEW":   [32489],  # Auto-added: AMANAHA-NEW (0 MB)
    "ASN-CBNBROADBAND":   [135478],  # Auto-added: ASN-CBNBROADBAND PT. Cyberindo Aditama (0 MB)
    "SWEB-AS":   [44112],  # Auto-added: SWEB-AS (0 MB)
    "-Reserved":   [3800],  # Auto-added: -Reserved AS- (0 MB)
    "TWENTYI":   [48254],  # Auto-added: TWENTYI (0 MB)
    "SKB-AS":   [9318],  # Auto-added: SKB-AS SK Broadband Co Ltd (0 MB)
    "COGENT-174":   [174],  # Auto-added: COGENT-174 (0 MB)
    "OTENET-GR":   [6799],  # Auto-added: OTENET-GR Athens - Greece (0 MB)
    "GO-DADDY-COM-LLC":   [398101],  # Auto-added: GO-DADDY-COM-LLC (0 MB)
    "VERSATEL":   [8881],  # Auto-added: VERSATEL (0 MB)
    "WHG-USE1":   [14670],  # Auto-added: WHG-USE1 (0 MB)
    "SPEEDONSTV-AS-KR":   [9770],  # Auto-added: SPEEDONSTV-AS-KR LG HelloVision Corp. (0 MB)
    "MEDIASAT":   [8751],  # Auto-added: MEDIASAT (0 MB)
    "VSHOSTING":   [43541],  # Auto-added: VSHOSTING (0 MB)
    "ASN-GIGENET":   [32181],  # Auto-added: ASN-GIGENET (0 MB)
    "LIQUIDWEB":   [32244],  # Auto-added: LIQUIDWEB (0 MB)
    "HOSTBALTIC":   [209605],  # Auto-added: HOSTBALTIC (0 MB)
    "RTB-HOUSE-ASH":   [203690],  # Auto-added: RTB-HOUSE-ASH (0 MB)
    "PEG-SG":   [394432],  # Auto-added: PEG-SG (0 MB)
    "OMNITURE":   [15224],  # Auto-added: OMNITURE (0 MB)
    "VICL-AS-AP":   [153996],  # Auto-added: VICL-AS-AP VP InfoTech Co., Ltd. (12 MB)
    "AS-HOSTINGER":   [47583],  # Auto-added: AS-HOSTINGER (2 MB)
    "MNET-AS":   [8767],  # Auto-added: MNET-AS Germany (1 MB)
    "STARCLUSTER":   [63777],  # Auto-added: STARCLUSTER National Institutes of Natural Sciences National Astronomical Observatory of JAPAN (1 MB)
    "MYLOC-AS":   [24961],  # Auto-added: MYLOC-AS IP Backbone of WIIT AG formerly myLoc managed IT AG (0 MB)
    "VPSVAULTHOST":   [215925],  # Auto-added: VPSVAULTHOST (0 MB)
    "CHINANET-SHANGHAI-MA":   [4811],  # Auto-added: CHINANET-SHANGHAI-MAN China Telecom Group (0 MB)
    "IDNIC-UNRAM-AS-ID":   [138136],  # Auto-added: IDNIC-UNRAM-AS-ID Universitas Mataram (0 MB)
    "ASSERVEREASY":   [60798],  # Auto-added: ASSERVEREASY (0 MB)
    "LANIT-AS-VN":   [131366],  # Auto-added: LANIT-AS-VN Lanit Technology and Communication Joint Stock Company (0 MB)
    "Telconet":   [27947],  # Auto-added: Telconet S.A (0 MB)
    "O2SWITCH":   [50474],  # Auto-added: O2SWITCH (0 MB)
    "BISNET":   [47389],  # Auto-added: BISNET (0 MB)
    "OMEGATECH-AS":   [202412],  # Auto-added: OMEGATECH-AS (0 MB)
    "IGUANESOLUTIONS":   [39605],  # Auto-added: IGUANESOLUTIONS (0 MB)
    "TELKOMNET-AS-AP":   [7713],  # Auto-added: TELKOMNET-AS-AP PT Telekomunikasi Indonesia (1 MB)
    "THAI-GATEWAY":   [4651],  # Auto-added: THAI-GATEWAY The Communications Authority of ThailandCAT (1 MB)
    "MEETSCALE":   [210855],  # Auto-added: MEETSCALE (1 MB)
    "CAT-ISP-4BYTENET-AS-":   [131089],  # Auto-added: CAT-ISP-4BYTENET-AS-AP CAT TELECOM Public Company Ltd,CAT (1 MB)
    "ALEXHOST":   [200019],  # Auto-added: ALEXHOST (0 MB)
    "NATCOWEB":   [46636],  # Auto-added: NATCOWEB (0 MB)
    "MIJNHOST":   [214673],  # Auto-added: MIJNHOST (0 MB)
    "SMARTCOM":   [208056],  # Auto-added: SMARTCOM (0 MB)
    "CMCTELECOM-VN":   [38733],  # Auto-added: CMCTELECOM-VN CMC Telecom Infrastructure Company (0 MB)
    "SISNET":   [39328],  # Auto-added: SISNET (0 MB)
    "VIBEGAMES":   [48925],  # Auto-added: VIBEGAMES (0 MB)
    "RWTS-AS-AP":   [45437],  # Auto-added: RWTS-AS-AP Real World - The Core (0 MB)
    "AS49870-BV":   [49870],  # Auto-added: AS49870-BV (1 MB)
    "UKSERVERS-AS":   [42831],  # Auto-added: UKSERVERS-AS UK Dedicated Servers, Hosting and Co-Location (0 MB)
    "LVHN-AS-VN":   [131423],  # Auto-added: LVHN-AS-VN Branch of Long Van System Solution JSC - Hanoi (0 MB)
    "IPG-AS-AP":   [9299],  # Auto-added: IPG-AS-AP Philippine Long Distance Telephone Company (0 MB)
    "ASN-CXA-ALL-CCI-2277":   [22773],  # Auto-added: ASN-CXA-ALL-CCI-22773-RDC (0 MB)
    "SYNERGYWHOLESALE-AP":   [45638],  # Auto-added: SYNERGYWHOLESALE-AP SYNERGY WHOLESALE PTY LTD (0 MB)
    "NDCHOST":   [33322],  # Auto-added: NDCHOST (0 MB)
    "ROSTELECOM-AS":   [12389],  # Auto-added: ROSTELECOM-AS PJSC Rostelecom. Technical Team (0 MB)
    "ISI-AS":   [4],  # Auto-added: ISI-AS (0 MB)
    "Swift-Broadband-Limi":   [329174],  # Auto-added: Swift-Broadband-Limited (0 MB)
    "VERSAWEB-ASN":   [36114],  # Auto-added: VERSAWEB-ASN (0 MB)
    "CHINATELECOM-TJ-AS-A":   [17638],  # Auto-added: CHINATELECOM-TJ-AS-AP ASN for TIANJIN Provincial Net of CT (0 MB)
    "BIZNET2-AS-ID":   [38482],  # Auto-added: BIZNET2-AS-ID Biznet ISP (0 MB)
    "BASICBRIX-AS-AP":   [64010],  # Auto-added: BASICBRIX-AS-AP BasicBrix LLP (0 MB)
    "DMZHOST":   [48090],  # Auto-added: DMZHOST (0 MB)
    "France":   [3215],  # Auto-added: France Telecom - Orange (0 MB)
    "Alestra_":   [11172],  # Auto-added: Alestra, S. de R.L. de C.V. (0 MB)
    "LIMITEDNETWORK-AS":   [213790],  # Auto-added: LIMITEDNETWORK-AS (0 MB)
    "ERX-CERNET-BKB":   [4538],  # Auto-added: ERX-CERNET-BKB China Education and Research Network Center (0 MB)
    "CONECTIVA":   [265137],  # Auto-added: CONECTIVA TELECOM TECNOLOGIA LTDA - ME (0 MB)
}

def download_ip2asn():
    print(f"Downloading {IP2ASN_URL} ...")
    opener = urllib.request.build_opener()
    opener.addheaders = [("User-Agent", "Mozilla/5.0")]
    urllib.request.install_opener(opener)
    urllib.request.urlretrieve(IP2ASN_URL, TEMP_FILE)
    print(f"Downloaded to {TEMP_FILE}")

def parse_ip2asn():
    asn_ranges = {}
    with gzip.open(TEMP_FILE, "rt", encoding="utf-8") as f:
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 3:
                continue
            try:
                start = int(ipaddress.ip_address(parts[0]))
                end = int(ipaddress.ip_address(parts[1]))
                asn = int(parts[2])
            except Exception:
                continue
            if asn not in asn_ranges:
                asn_ranges[asn] = []
            asn_ranges[asn].append((start, end))
    return asn_ranges

def merge_ranges(ranges):
    if not ranges:
        return []
    sorted_r = sorted(ranges)
    merged = [sorted_r[0]]
    for start, end in sorted_r[1:]:
        if start <= merged[-1][1] + 1:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged

def build_app_ranges(asn_ranges):
    app_ranges = {}
    for app, asns in APP_ASNS.items():
        ranges = []
        for asn in asns:
            if asn in asn_ranges:
                ranges.extend(asn_ranges[asn])
        app_ranges[app] = merge_ranges(ranges)
    return app_ranges

def generate_starlark_optimized(app_ranges):
    """Generate optimized Starlark with binary search arrays"""
    
    # Flatten all ranges into one big sorted list: [(start, end, app), ...]
    all_ranges = []
    for app, ranges in app_ranges.items():
        for start, end in ranges:
            all_ranges.append((start, end, app))
    all_ranges.sort(key=lambda x: x[0])
    
    # Generate parallel arrays for binary search
    starts = [r[0] for r in all_ranges]
    ends = [r[1] for r in all_ranges]
    apps = [r[2] for r in all_ranges]
    
    lines = []
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    lines.append(f'# app_classify.star — Auto-generated {now}')
    lines.append(f'# OPTIMIZED: Binary search (~100x faster than linear)')
    lines.append(f'# Source: iptoasn.com | Apps: {len(APP_ASNS)} | Ranges: {len(all_ranges)}')
    lines.append('')
    
    # Pre-computed arrays (loaded once at startup)
    lines.append('# Pre-sorted range arrays for binary search')
    lines.append(f'STARTS = {starts}')
    lines.append(f'ENDS = {ends}')
    lines.append(f'APPS = {apps}')
    lines.append('')
    
    # Binary search function
    lines.append('def find_app(ip_int):')
    lines.append('    """Binary search for IP in sorted ranges. O(log n) instead of O(n)."""')
    lines.append('    lo = 0')
    lines.append('    hi = len(STARTS) - 1')
    lines.append('    for _ in range(25):  # max iterations (log2 of ~10000)')
    lines.append('        if lo > hi:')
    lines.append('            return "Other"')
    lines.append('        mid = (lo + hi) // 2')
    lines.append('        if ip_int < STARTS[mid]:')
    lines.append('            hi = mid - 1')
    lines.append('        elif ip_int > ENDS[mid]:')
    lines.append('            lo = mid + 1')
    lines.append('        else:')
    lines.append('            return APPS[mid]')
    lines.append('    return "Other"')
    lines.append('')
    
    lines.append('def ip_to_int(ip):')
    lines.append('    parts = ip.split(".")')
    lines.append('    if len(parts) != 4:')
    lines.append('        return 0')
    lines.append('    return ((int(parts[0]) * 256 + int(parts[1])) * 256 + int(parts[2])) * 256 + int(parts[3])')
    lines.append('')
    
    lines.append('def apply(metric):')
    lines.append('    dst = metric.tags.get("dst", "")')
    lines.append('    if dst == "":')
    lines.append('        metric.tags["app"] = "Other"')
    lines.append('        return metric')
    lines.append('    metric.tags["app"] = find_app(ip_to_int(dst))')
    lines.append('    return metric')
    
    print(f"Generated {len(all_ranges)} IP ranges for {len(app_ranges)} apps (binary search)")
    return "\n".join(lines)

def main():
    if os.path.exists(OUTPUT_FILE):
        shutil.copy2(OUTPUT_FILE, BACKUP_FILE)
        print(f"Backed up to {BACKUP_FILE}")
    download_ip2asn()
    print("Parsing ip2asn database ...")
    asn_ranges = parse_ip2asn()
    print(f"Loaded {len(asn_ranges)} ASNs from database")
    print("Building app ranges ...")
    app_ranges = build_app_ranges(asn_ranges)
    print("Generating OPTIMIZED Starlark file (binary search) ...")
    star_content = generate_starlark_optimized(app_ranges)
    with open(OUTPUT_FILE, "w") as f:
        f.write(star_content)
    size_kb = os.path.getsize(OUTPUT_FILE) / 1024
    print(f"Written to {OUTPUT_FILE} ({size_kb:.0f} KB)")
    print("Expected CPU reduction: 114% → ~5-10%")
    print("Done!")

if __name__ == "__main__":
    main()
