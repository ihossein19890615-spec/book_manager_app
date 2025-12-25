# -*- coding: utf-8 -*-
import os, shutil, datetime, glob

class BackupManager:
    def __init__(self, db_path="library.db", backup_dir="backups", retention=20):
        self.db_path = db_path
        self.backup_dir = backup_dir
        self.retention = retention
        os.makedirs(self.backup_dir, exist_ok=True)

    def _timestamp(self):
        return datetime.datetime.now().strftime("%Y%m%d_%H%M%S")

    def make_backup(self) -> str:
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(self.db_path)
        ts = self._timestamp()
        dst = os.path.join(self.backup_dir, f"library_{ts}.db")
        shutil.copy2(self.db_path, dst)
        self._enforce_retention()
        return dst

    def _enforce_retention(self):
        files = sorted(glob.glob(os.path.join(self.backup_dir, "library_*.db")))
        while len(files) > self.retention:
            old = files.pop(0)
            try: os.remove(old)
            except: pass
