import io, zipfile
from pathlib import Path
import unittest
from src.exploratory.histdata.adapter import HistDataError, _iter_csv, parse_archive, validate_resume

def archive(path, csv=b'2024.01.01 00:00:00.001,2000.123456,2000.223456,0\n', name='DAT_ASCII_XAUUSD_T_202401.csv'):
    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        z.writestr(name,csv); z.writestr('status.txt','synthetic status')

class HistDataTests(unittest.TestCase):
 def test_stream_decimal_raw_time_and_sequence(self):
    import tempfile
    tmp_path=Path(tempfile.mkdtemp())
    p=tmp_path/'synthetic.zip'; archive(p,b'2024.01.01 00:00:00.001,2000.123456,2000.223456,0\n\n2024.01.01 00:00:00.002,2000.000001,2001.000001,0\n')
    rows, meta=parse_archive(p); first=list(rows)[0]
    assert first.source_timestamp_text=='2024.01.01 00:00:00.001'
    assert first.source_row_seq==1 and str(first.bid)=='2000.123456' and meta['status_member']=='status.txt'
    rows,_=parse_archive(p); assert [r.source_row_seq for r in rows]==[1,3]

 def test_invalid_rows_rejected(self):
    import tempfile
    for csv in [b'bad\n', b'2024.01.01 00:00:00.001,1,1,0,extra\n', b'2024.01.01 00:00:00.001,2,1,0\n', b'2024.01.01 00:00:00.001,NaN,2,0\n', b'2024.01.01 00:00:00.001,1,2,0\n2024.01.01 00:00:00.001,1,2,0\n', b'2024.01.01 00:00:00.002,1,2,0\n2024.01.01 00:00:00.001,1,2,0\n']:
     tmp_path=Path(tempfile.mkdtemp())
     p=tmp_path/'synthetic.zip'; archive(p,csv); rows,_=parse_archive(p)
     with self.assertRaises(HistDataError): list(rows)

 def test_path_traversal_rejected(self):
    import tempfile
    tmp_path=Path(tempfile.mkdtemp())
    p=tmp_path/'unsafe.zip'; archive(p,name='../DAT_ASCII_XAUUSD_T_202401.csv')
    with self.assertRaisesRegex(HistDataError,'unsafe'): parse_archive(p)

 def test_corrupt_zip_rejected(self):
    import tempfile
    tmp_path=Path(tempfile.mkdtemp())
    p=tmp_path/'bad.zip'; p.write_bytes(b'not zip')
    with self.assertRaises(HistDataError): parse_archive(p)

 def test_resume_conflicts(self):
    a={'archive_sha256':'a','parser_version':'1','schema_version':'1','authority_refs':[]}
    validate_resume(a,a)
    b={**a,'archive_sha256':'b'}
    with self.assertRaisesRegex(HistDataError,'archive_sha256'): validate_resume(a,b)
