"""公開來源清單。discovery = 從公會首頁尋找公開名錄連結，非已驗證的名錄。"""
GOV = 'https://data.gov.tw/dataset/9517'
GOV_FALLBACK = 'https://opdadm.moi.gov.tw/api/v1/no-auth/resource/api/dataset/6B5F6233-BF03-496C-8F9A-4C6E5C5DA9DC/resource/730A1DE8-94E1-4B45-8DD1-65B73B5EC09A/download'
CITIES = '臺北市 新北市 桃園市 臺中市 臺南市 高雄市 基隆市 新竹市 嘉義市 新竹縣 苗栗縣 彰化縣 南投縣 雲林縣 嘉義縣 屏東縣 宜蘭縣 花蓮縣 臺東縣 澎湖縣 金門縣 連江縣'.split()
# (公會區域, URL, 解析策略)
GUILDS = [
('臺北市','https://www.arch.org.tw/','discovery'),
('新北市','https://www.ntcaa.org.tw/Services/','discovery'),
('桃園市','https://old.tyaa.org.tw/','discovery'),
('臺中市','https://www.tccarch.org.tw/','discovery'),
('臺南市','https://www.tnaa.org.tw/Service/Members','directory'),
('高雄市','https://www.kaa.org.tw/account_list.php','directory'),
('基隆市','https://www.archkeelung.org/','discovery'),
('新竹市','https://haa-archi.org.tw/member_search.php','directory'),
('嘉義市','https://www.ccaa.org.tw/','discovery'),
('新竹縣','https://hccarch.org.tw/','discovery'),
('苗栗縣','https://mlaa.org.tw/architects/','directory'),
('彰化縣','https://www.charch.org.tw/','discovery'),
('南投縣','https://www.ntaa.org.tw/','discovery'),
('雲林縣','https://www.yunlinarch.org.tw/','discovery'),
('嘉義縣','https://chiayi-caa.org.tw/member.aspx','directory'),
('屏東縣','https://www.pcaa.org.tw/index.php?information_id=35&route=information%2Finformation','directory'),
('宜蘭縣','https://www.yilan-archi.org.tw/memberInfo.php','directory'),
('花蓮縣','https://www.hcaa.org.tw/','discovery'),
('臺東縣',None,'unlocated'),
('澎湖縣','https://www.paa.org.tw/directory','directory'),
('金門縣／連江縣','https://www.fjaa.org/','discovery'),
]
SOURCES = [dict(id='guild-'+city, name=(city if '／' not in city else '福建金門馬祖地區')+'建築師公會會員名錄',city=city,url=url,mode=mode,priority=1) for city,url,mode in GUILDS]
SOURCES += [dict(id='888',name='888 營建互聯網',city='全國',url='https://www.888civil.com/vendor/search/建築師/1',mode='vendor',priority=2), dict(id='uro',name='臺北市都市更新處整建維護專業建築師諮詢名冊',city='北北基桃',url='https://uro.gov.taipei/News_Content.aspx?n=9CAC69257CFAC70E&s=3D1C3C3D8BA45985&sms=1635F69C7777535B',mode='attachments',priority=3)]
