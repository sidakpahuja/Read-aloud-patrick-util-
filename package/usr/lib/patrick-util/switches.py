"""Small reversible changes to existing, user-selected game settings."""
import os, re, tempfile, json, stat, uuid
from pathlib import Path
import core
from decimal import Decimal,InvalidOperation

def same(a,b):
    if a.lower()==b.lower():return True
    try:return Decimal(a)==Decimal(b)
    except InvalidOperation:return False


ATOM=r'(?:true|false|[-+]?(?:[0-9]+(?:\.[0-9]*)?|\.[0-9]+)(?:e[-+]?[0-9]+)?)'
LINE=re.compile(r'^[ \t]*([\w.:-]+)[ \t]*=[ \t]*('+ATOM+r')[ \t]*(?:[;#].*)?$',re.I)
def read(p):
    if p.suffix.lower() not in ('.cfg','.ini','.conf','.toml','.properties'):
        raise ValueError('Choose a .cfg, .ini, .conf, .toml or .properties file.')
    s=p.lstat()
    if not stat.S_ISREG(s.st_mode) or s.st_size>4194304 or s.st_nlink!=1 or s.st_uid!=os.getuid():
        raise ValueError('Choose a regular file you own under 4 MB without links.')
    data=p.read_bytes().decode('utf-8')
    if '\0' in data:raise ValueError('Binary settings are unsupported.')
    return data

def entries(data):
    table={}
    section=''
    pos=0
    for line in data.splitlines(True):
        stripped=line.strip().lstrip('\ufeff')
        if stripped.startswith('['):section=stripped.split(']',1)[0]+']'
        m=LINE.fullmatch(line.rstrip('\r\n').lstrip('\ufeff'))
        if m:
            name=(section+' '+m[1]).strip()
            start=pos+m.start(2)+(1 if line.startswith('\ufeff') else 0)
            table[name]=None if name in table else (start,m[2])
        pos+=len(line)
    return {k:v for k,v in table.items() if v}

def replace(p,data,before=None):
    p.parent.mkdir(parents=True,exist_ok=True,mode=0o700)
    with tempfile.NamedTemporaryFile(dir=p.parent,delete=False) as f:
        tmp=Path(f.name)
        try:
            f.write(data.encode('utf-8'))
            f.flush()
            os.fsync(f.fileno())
            if before is not None:
                if read(p)!=before:raise ValueError('File changed. Retry with the game closed.')
                tmp.chmod(p.stat().st_mode & 0o777)
            os.replace(tmp,p)
            fd=os.open(p.parent,os.O_DIRECTORY)
            try:os.fsync(fd)
            finally:os.close(fd)
        finally:tmp.unlink(missing_ok=True)

class Store:
    def __init__(self):
        self.file=core.BASE/'switches.json'
        self.rows=json.loads(self.file.read_text()) if self.file.exists() else []
    def commit(self):
        replace(self.file,json.dumps(self.rows,indent=2))
    def add(self,p,key,value,title):
        if key not in entries(read(p)):raise ValueError('Choose a unique numeric or boolean key.')
        if not re.fullmatch(ATOM,value,re.I) or len(value)>30:raise ValueError('Use a number, true or false.')
        if any(x['path']==str(p) and x['key']==key for x in self.rows):raise ValueError('Already added.')
        self.rows.append(dict(path=str(p),key=key,value=value,title=title or key))
        self.commit()
    def toggle(self,row):
        p=Path(row['path'])
        data=read(p)
        entry=entries(data).get(row['key'])
        if not entry:raise ValueError('Missing or ambiguous key. Original backup: '+row.get('backup','none'))
        pos,current=entry
        if 'old' in row:
            target=row['old']
            if not (same(current,row['value']) or same(current,target)):
                raise ValueError('Changed externally. Nothing overwritten. Original value '+target+'. Backup: '+row['backup'])
            if current!=target:replace(p,data[:pos]+target+data[pos+len(current):],data)
            del row['old']
            self.commit()
        else:
            target=row['value']
            if same(target,current):raise ValueError('Already set outside Patrick. No change needed.')
            if (target.lower() in ('true','false')) != (current.lower() in ('true','false')):
                raise ValueError('Use the same type as the original value.')
            backup=core.BASE/'switch-backups'/(uuid.uuid4().hex+p.suffix)
            replace(backup,data)
            row.update(old=current,backup=str(backup))
            self.commit()  # Write ahead so a crash never loses the original.
            replace(p,data[:pos]+target+data[pos+len(current):],data)
