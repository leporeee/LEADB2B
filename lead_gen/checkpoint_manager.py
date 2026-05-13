import json
import os
import shutil
from datetime import datetime
try:
    from .config import CHECKPOINT_FILE, RAW_DIR, BACKUP_DIR
except ImportError:
    from config import CHECKPOINT_FILE, RAW_DIR, BACKUP_DIR

class CheckpointManager:
    def __init__(self):
        self.checkpoint_path = CHECKPOINT_FILE
        self.raw_dir = RAW_DIR
        self.backup_dir = BACKUP_DIR

    def load_checkpoint(self):
        if os.path.exists(self.checkpoint_path):
            try:
                with open(self.checkpoint_path, 'r', encoding='utf-8') as f:
                    return json.load(f)
            except Exception as e:
                print(f"Error loading checkpoint: {e}")
        return None

    def save_checkpoint(self, completed_pairs, current_pair, total_leads):
        data = {
            "completed_pairs": completed_pairs,
            "current_pair": current_pair,
            "total_leads": total_leads,
            "last_updated": datetime.now().isoformat()
        }
        with open(self.checkpoint_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)

    def delete_checkpoint(self):
        if os.path.exists(self.checkpoint_path):
            os.remove(self.checkpoint_path)

    def backup_data(self):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        target_backup = os.path.join(self.backup_dir, timestamp)
        os.makedirs(target_backup, exist_ok=True)

        # Backup checkpoint if exists
        if os.path.exists(self.checkpoint_path):
            shutil.move(self.checkpoint_path, os.path.join(target_backup, "checkpoint.json"))

        # Backup raw data
        if os.path.exists(self.raw_dir):
            for filename in os.listdir(self.raw_dir):
                shutil.move(os.path.join(self.raw_dir, filename), os.path.join(target_backup, filename))

        print(f"📦 Dati precedenti salvati in {target_backup}")
        return target_backup

    def save_raw_data(self, sector, city, data):
        filename = f"{sector.replace(' ', '_')}-{city.replace(' ', '_')}.json"
        filepath = os.path.join(self.raw_dir, filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
