from pathlib import Path
import sys,threading,tempfile,http.client,secrets,os,json,time,hashlib,subprocess as sp
sys.path.insert(0,str(Path(sys.argv[1]).resolve()))
import phone72 as p,cv2,numpy as np
from http.client import HTTPConnection
def post(s,blobs,**patch):
    c=HTTPConnection(*s.server_address,timeout=5)
    hdr={'X-Session':s.key,'Origin':'http://'+s.authority,'X-Parts':','.join(str(len(x)) for x in blobs)}
    hdr.update(patch)
    c.request('POST','/receive',body=b''.join(blobs),headers=hdr)
    r=c.getresponse()
    data=(r.status,r.read())
    c.close()
    return data
with tempfile.TemporaryDirectory() as tmp:
    root=Path(tmp)/'new'
    img=np.zeros((48,64,3),dtype=np.uint8)
    img[:,:32,1]=180
    jpg=cv2.imencode('.jpg',img)[1].tobytes()
    vid=str(Path(tmp)/'fixture.mp4')
    w=cv2.VideoWriter(vid,cv2.VideoWriter_fourcc(*'mp4v'),8,(64,48))
    for i in range(8):w.write(np.roll(img,3*i,axis=1))
    w.release()
    mp4=Path(vid).read_bytes()
    s=p.make_server('127.0.0.1',root,60)
    th=threading.Thread(target=p.serve,args=(s,),daemon=True);th.start()
    code='http://'+s.authority+'/#'+s.key
    assert cv2.QRCodeDetector().detectAndDecode(cv2.imdecode(np.frombuffer(p.qr(code),np.uint8),0))[0]==code
    c=HTTPConnection(*s.server_address,timeout=5)
    c.request('GET','/')
    r=c.getresponse();body=r.read().decode()
    assert r.status==200 and s.key not in body and 'video/*' in body and 'image/*' in body
    c.close()
    assert post(s,[jpg],**{'X-Session':'no'})[0]==403
    assert post(s,[jpg],Origin='http://other')[0]==403
    assert post(s,[jpg,b'abc-not-a-video'*5])[0]==400
    assert post(s,[jpg]*11)[0]==400
    assert post(s,[jpg],**{'X-Parts':'999999999'})[0]==400
    assert not root.exists() or not list(root.iterdir())
    status,key=post(s,[jpg,mp4])
    th.join(3)
    assert status==201 and not th.is_alive() and not s.active()
    record=p.lookup(key.decode(),root)
    assert record['files']==['01.jpg','02.mp4']
    f=Path(record['folder'])
    for name,blob in zip(record['files'],[jpg,mp4]):assert (f/name).read_bytes()==blob
    movie=cv2.VideoCapture(str(f/'02.mp4'))
    assert movie.isOpened() and int(movie.get(cv2.CAP_PROP_FRAME_COUNT))==8 and movie.read()[0]
    movie.release()
    (f/'01.jpg').write_bytes(jpg[:-2]+b'00')
    try:p.lookup(key.decode(),root);raise AssertionError()
    except ValueError:pass
    try:p.lookup('../0000000',root);raise AssertionError()
    except ValueError:pass
    other=p.make_server('127.0.0.1',root,0)
    assert not other.active()
    other.server_close()
    print('PASS: QR, page, wrong session, other origin, format, count, declared length, cleanup, single use, JPEG, MP4 (8 frames), tamper, path, expiry')
    js=body.split('<script>')[1].split('</script>')[0]
    sp.run(['node','--check','-'],input=js.encode(),check=True)
