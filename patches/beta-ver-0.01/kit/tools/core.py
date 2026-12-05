import hashlib
import os
from pathlib import Path, PurePosixPath
import shutil
import tempfile

def sha(data):
    if isinstance(data, Path):
        with data.open('rb') as f:
            return hashlib.file_digest(f, 'sha256').hexdigest()
    return hashlib.sha256(data).hexdigest()

def target(root, relative):
    parts=PurePosixPath(relative).parts
    if not parts or any(':' in p or '\\' in p or p in ('..','/','.') for p in parts):
        raise ValueError('잘못된 파일 경로 · '+str(relative))
    dest=root.joinpath(*parts)
    if not dest.resolve().is_relative_to(root.resolve()):
        raise ValueError('폴더 밖 경로 · '+str(relative))
    return dest

def atomic(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, name=tempfile.mkstemp(prefix='.beta-',dir=path.parent)
    try:
        with os.fdopen(fd,'wb') as out:
            if isinstance(data,Path):
                with data.open('rb') as src:shutil.copyfileobj(src,out,1024*1024)
            else:out.write(data)
            out.flush()
            os.fsync(out.fileno())
        os.replace(name,path)
    finally:
        Path(name).unlink(missing_ok=True)
