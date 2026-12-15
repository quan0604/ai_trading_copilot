import hashlib, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
from src.exploratory.histdata.adapter import HistDataError, build_manifest, download_archive, parse_archive, validate_resume

def makezip(path, rows=b'20240101 000000001,2000.123456,2000.223456,0\n', member='DAT_ASCII_XAUUSD_T_202401.csv', status=True):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr(member,rows)
        if status: z.writestr('status.txt','synthetic status')
    return Path(path).read_bytes()
class Response:
    status=200
    def __init__(self,data,ctype='application/zip'): self.data=data; self.pos=0; self.headers={'Content-Type':ctype}
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def read(self,n):
        b=self.data[self.pos:self.pos+n];self.pos+=len(b);return b
class HistDataTests(unittest.TestCase):
 def setUp(self): self.tmp=Path(tempfile.mkdtemp())
 def test_f01_format_raw_timestamp_sequence_and_decimal(self):
    p=self.tmp/'ok.zip'; makezip(p,b'20240101 000000001,2000.123456,2000.223456,0\n\n20240131 235959999,2000.000001,2001.000001,0\n')
    rows,meta=parse_archive(p); r=list(rows)
    self.assertEqual(r[0].source_timestamp_text,'20240101 000000001');self.assertEqual(str(r[0].bid),'2000.123456')
    self.assertEqual([x.source_row_seq for x in r],[1,3]);self.assertEqual(meta['source_month'],'2024-01')
 def test_f02_duplicate_and_order_fail_bounded(self):
    for data in [b'20240101 000000001,1,2,0\n20240101 000000001,1,2,0\n',b'20240101 000000002,1,2,0\n20240101 000000001,1,2,0\n']:
     p=self.tmp/'bad.zip';makezip(p,data);ticks,_=parse_archive(p)
     with self.assertRaises(HistDataError):list(ticks)
 def test_f01_invalid_legacy_timestamp_and_quotes(self):
    for row in [b'2024.01.01 00:00:00.001,1,2,0\n',b'20240101 000000001,2,1,0\n',b'20240101 000000001,NaN,2,0\n',b'20240101 000000001,1,2,0,extra\n']:
     p=self.tmp/'bad.zip';makezip(p,row);ticks,_=parse_archive(p)
     with self.assertRaises(HistDataError):list(ticks)
 def test_f07_month_member_boundary_status_and_empty(self):
    p=self.tmp/'wrong.zip';makezip(p,b'20240201 000000001,1,2,0\n');ticks,_=parse_archive(p)
    with self.assertRaisesRegex(HistDataError,'outside'):list(ticks)
    p=self.tmp/'nostatus.zip';makezip(p,status=False)
    with self.assertRaises(HistDataError):parse_archive(p)
    p=self.tmp/'empty.zip';makezip(p,b'')
    with self.assertRaisesRegex(HistDataError,'empty'):parse_archive(p)
 def test_path_crc_and_zip_validation(self):
    p=self.tmp/'unsafe.zip';makezip(p,member='../DAT_ASCII_XAUUSD_T_202401.csv')
    with self.assertRaisesRegex(HistDataError,'unsafe'):parse_archive(p)
    with self.assertRaises(HistDataError):parse_archive(self.tmp/'missing.zip')
 def test_f03_atomic_preserves_existing_on_failure(self):
    dest=self.tmp/'already.zip';dest.write_bytes(b'keep')
    with patch('urllib.request.urlopen',return_value=Response(b'not zip')):
     with self.assertRaises(HistDataError):download_archive('https://www.histdata.com/download',dest)
    self.assertEqual(dest.read_bytes(),b'keep')
    self.assertEqual(list(self.tmp.glob('.histdata-*')),[])
 def test_f06_post_form_and_no_token_leak(self):
    data=makezip(self.tmp/'source.zip');dest=self.tmp/'download.zip'; seen={}
    def fake(req,timeout):seen['method']=req.method;seen['body']=req.data;return Response(data)
    with patch('urllib.request.urlopen',side_effect=fake): result=download_archive('https://www.histdata.com/download',dest,form_data={'tk':'secret-token','date':'202401'})
    self.assertEqual(seen['method'],'POST');self.assertIn(b'tk=secret-token',seen['body']);self.assertNotIn('secret-token',str(result))
    self.assertEqual(result['archive_sha256'],hashlib.sha256(dest.read_bytes()).hexdigest())
 def test_f06_http_errors_and_non_histdata_blocked(self):
    with self.assertRaises(HistDataError):download_archive('http://www.histdata.com/x',self.tmp/'x.zip')
    with patch('urllib.request.urlopen',return_value=Response(b'<html>denied</html>','text/html')):
     with self.assertRaises(HistDataError):download_archive('https://www.histdata.com/x',self.tmp/'x.zip')
 def test_f04_manifest_provenance_and_hash_mismatch(self):
    p=self.tmp/'source.zip';data=makezip(p)
    dl={'archive_sha256':hashlib.sha256(data).hexdigest(),'byte_count':len(data),'source_url':'https://www.histdata.com/x','http_status':200,'content_type':'application/zip'}
    m=build_manifest(p,dl,'2026-01-01T00:00:00Z')
    self.assertEqual(m.row_count,1);self.assertEqual(m.source_month,'2024-01');self.assertEqual(m.schema_version,'histdata-generic-ascii-tick-v1');self.assertTrue(m.csv_sha256);self.assertTrue(m.status_sha256)
    with self.assertRaisesRegex(HistDataError,'mismatch'):build_manifest(p,{**dl,'byte_count':1},'now')
 def test_f05_resume_requires_all_immutable_fields(self):
    values={k:'v' for k in ('source_url','archive_sha256','csv_sha256','status_sha256','parser_version','schema_version','source_month','authority_refs')}
    validate_resume(values,values)
    for key in values:
     partial=dict(values);del partial[key]
     with self.assertRaisesRegex(HistDataError,key):validate_resume(partial,values)
     changed=dict(values);changed[key]='other'
     with self.assertRaisesRegex(HistDataError,key):validate_resume(values,changed)
if __name__=='__main__':unittest.main()
