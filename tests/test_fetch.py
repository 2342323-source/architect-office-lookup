import sys, unittest
from pathlib import Path
from collections import defaultdict
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from fetch_data import name, phone, choose, vendor_rows, table_rows, validate, decode
from bs4 import BeautifulSoup
class Test(unittest.TestCase):
    def test_norm(self):self.assertEqual(name(' Ａ．臺灣聯合建築師事務所 '),'a台灣')
    def test_phone(self):
        for raw,exp in [('(05) 283-7968','05-2837968'),('02-23456789#123','02-23456789 分機123'),('037-321784','037-321784'),('0932-123456','0932-123456'),('05-2837968','05-2837968')]:self.assertEqual(phone(raw),exp)
    def test_duplicate(self):
        m={'a':{'地址':'嘉義市測試路1號','建築師姓名':'測試甲'},'b':{'地址':'嘉義市測試路2號','建築師姓名':'測試乙'}}; idx={'測試':['a','b']}
        x={'office':'測試建築師事務所','address':'嘉義市測試路2號','person':''};self.assertEqual(choose(x,idx,m),'b');x['address']='';self.assertIsNone(choose(x,idx,m));x['address']='嘉義市測試路3號';self.assertIsNone(choose(x,idx,m))
    def test_vendor(self):
        s=BeautifulSoup('<div><a>測試甲建築師事務所</a><span>0.0(0)</span><span>05-1234567</span><span>嘉義市 嘉義市測試路1號</span></div><div><span>點擊數:1</span><a>測試乙建築師事務所</a></div>','html.parser'); self.assertEqual(len(vendor_rows(s,'https://example.org')),1)
    def test_table(self):self.assertEqual(table_rows([['事務所名稱','電話','傳真'],['測試建築師事務所','05-1234567','05-7654321']],'x')[0]['fax'],'05-7654321')
    def test_gate(self):
        with self.assertRaises(AssertionError):validate([])
    def test_decode(self):self.assertEqual(decode('建築師'.encode('big5')),'建築師')
if __name__=='__main__':unittest.main()
