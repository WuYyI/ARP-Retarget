import os
import json
import logging

logger = logging.getLogger(__name__)

class QueueManager:
    def __init__(self, config):
        self.config = config
        self.queue_path = config.queue_file_path

    def load(self):
        """Loads index from disk if it exists."""
        if not os.path.exists(self.queue_path):
            return []
        
        try:
            with open(self.queue_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data if isinstance(data, list) else []
        except Exception as e:
            logger.error(f"Failed to load queue: {e}")
            return []

    def save(self, queue):
        """Saves current queue to disk."""
        try:
            with open(self.queue_path, 'w', encoding='utf-8') as f:
                json.dump(queue, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save queue: {e}")

    def generate_jobs(self):
        """Scans directories and generates the job list."""
        blend_files = self._scan_files(self.config.input_blend_path, ".blend")
        fbx_files = self._scan_files(self.config.input_fbx_path, ".fbx")

        if not blend_files:
            logger.error(f"No .blend files found in {self.config.input_blend_path}")
            return []
        if not fbx_files:
            logger.error(f"No .fbx files found in {self.config.input_fbx_path}")
            return []

        logger.info(f"Scanned: {len(blend_files)} blend files, {len(fbx_files)} fbx files.")
        
        queue = []
        for b_path in blend_files:
            for f_path in fbx_files:
                job = self._create_job_entry(b_path, f_path)
                queue.append(job)
        
        return queue

    def _scan_files(self, path, ext):
        files = []
        if os.path.isfile(path) and path.lower().endswith(ext):
            files.append(path)
        elif os.path.isdir(path):
            for root, _, filenames in os.walk(path):
                for f in filenames:
                    if f.lower().endswith(ext):
                        files.append(os.path.join(root, f))
        return files

    def _create_job_entry(self, blend_path, fbx_path):
        b_name = os.path.splitext(os.path.basename(blend_path))[0]
        
        # Determine output path logic
        # If input FBX dir was a directory, we preserve relative structure
        if os.path.isdir(self.config.input_fbx_path):
            rel_path = os.path.relpath(fbx_path, self.config.input_fbx_path)
            rel_base = os.path.splitext(rel_path)[0]
            out_filename = f"{rel_base}_{b_name}.blend"
            out_path = os.path.join(self.config.output_dir, out_filename)
        else:
            # Flattened naming if single file input
            f_name = os.path.splitext(os.path.basename(fbx_path))[0]
            out_path = os.path.join(self.config.output_dir, f"{f_name}_{b_name}.blend")

        # Ensure directory exists immediately so we don't fail later
        os.makedirs(os.path.dirname(out_path), exist_ok=True)

        return {
            'blend': blend_path,
            'fbx': fbx_path,
            'output': out_path
        }

    def pop_job(self):
        """Removes the first job from the queue and saves changes."""
        queue = self.load()
        if queue:
            job = queue.pop(0)
            self.save(queue)
            return job
        return None

    def peek_job(self):
        """Returns the first job without removing it."""
        queue = self.load()
        return queue[0] if queue else None

    def remove_current_job(self):
        """Specifically removes the item at index 0."""
        self.pop_job()
