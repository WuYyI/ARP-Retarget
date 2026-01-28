import bpy
import os
import sys
import json
import logging
from bpy.app.handlers import persistent

from .engine import RetargetEngine
from .queue_manager import QueueManager

logger = logging.getLogger(__name__)

# Global reference for the handler to access
_scheduler_instance = None

@persistent
def _scheduler_handler_wrapper(dummy):
    if _scheduler_instance:
        _scheduler_instance.process_queue()

class Scheduler:
    def __init__(self, config):
        self.config = config
        self.queue_manager = QueueManager(config)
        self.engine = RetargetEngine(config)
        
        global _scheduler_instance
        _scheduler_instance = self

    def bootstrap(self):
        """Initial check: generate queue if needed, then start processing."""
        # 0. Log session start info
        logger.info(f"Targeting Job ID: {self.config.job_id}")
        logger.info(f"Queue File: {self.config.queue_file_path}")

        # 1. Check/Generate Queue
        queue = self.queue_manager.load()
        if not queue:
            logger.info("No existing queue for this config. Scanning for tasks...")
            queue = self.queue_manager.generate_jobs()
            if not queue:
                logger.info("No tasks to perform.")
                return
            self.queue_manager.save(queue)
        else:
            logger.info(f"Resuming existing queue ({len(queue)} jobs remaining).")
        
        # 2. Start Processing Loop
        # If the file for the first job is NOT the current file, we switch.
        first_job = queue[0]
        blend_path = first_job['blend']
        
        start_processing_immediately = False
        
        if self._is_current_file(blend_path):
             start_processing_immediately = True
        else:
            # We are in a default or wrong blend file. 
            # If we are starting fresh (bootstrap), we should spawn the correct one.
            # But avoiding infinite loops is key.
            # Open directly via operator if this is just startup.
            logger.info(f"Opening initial blend: {os.path.basename(blend_path)}")
            # For the very first open, we can use open_mainfile safe-ish 
            # because we haven't done any heavy lifting yet.
            # OR we can just use execv immediately to be consistent.
            self._switch_process(blend_path)
            return

        # Register handler
        self._register_handler()
        
        # If we are already in the right file, kick off manually because handler won't fire
        if start_processing_immediately:
            self.process_queue()

    def process_queue(self):
        """The main loop executed inside the Blender session."""
        sys.setrecursionlimit(2000)
        
        queue = self.queue_manager.load()
        
        while queue:
            job = queue[0]
            blend_path = job['blend']
            fbx_path = job['fbx']
            output_path = job['output']
            
            # Check context
            if not self._is_current_file(blend_path):
                logger.info(f"Context Switch Required: {os.path.basename(blend_path)}")
                self._switch_process(blend_path)
                return  # Should not be reached due to execv
            
            # Execute Job
            try:
                self.engine.process_job(fbx_path, output_path)
            except Exception as e:
                logger.error(f"Job failed with exception: {e}")
                import traceback
                traceback.print_exc()

            # Cleanup Session
            self.engine.final_session_cleanup()

            # Remove job from queue
            self.queue_manager.remove_current_job()
            queue = self.queue_manager.load() # Reload to be safe

        # Loop finished
        logger.info("All tasks in queue completed.")
        self._shutdown()

    def _is_current_file(self, target_path):
        current = bpy.data.filepath
        if not current: 
            return False
        return os.path.normpath(current) == os.path.normpath(target_path)

    def _switch_process(self, next_blend_path):
        """Restarts Blender with the new file using os.execv."""
        logger.info(f"Reforking process for: {next_blend_path}")
        
        # Reconstruct command
        # blender -b <blend> -P <script> -- <args>
        
        # Determine the path to the main script (run.py)
        # We assume this code is running from run.py or called via it.
        # But we need the absolute path to the entry script.
        # sys.argv[0] usually contains the script path in Blender context if -P was used.
        # If not, we might need to be explicit.
        
        # Let's inspect sys.argv to find the script path.
        # Usually: ['blender', '-b', '-P', 'path/to/script', '--', ...]
        
        script_path = None
        # Try to find the script path from sys.argv
        if "-P" in sys.argv:
            idx = sys.argv.index("-P")
            if idx + 1 < len(sys.argv):
                script_path = sys.argv[idx + 1]

        if not script_path:
             # Fallback manual path derivation
             script_path = os.path.join(os.path.dirname(__file__), 'run.py')
        
        cmd = [
            bpy.app.binary_path,
            "-b", next_blend_path,
            "-P", script_path,
            "--",
            self.config.input_blend_path,
            self.config.input_fbx_path,
            self.config.output_dir
        ]
        
        if self.config.preset_name:
            cmd.extend(["--preset", self.config.preset_name])
            
        # Add rotation args
        if self.config.source_rotation != (0, 0, 0):
            cmd.append("--rotation")
            cmd.extend([str(x) for x in self.config.source_rotation])

        logger.info(f"Exec: {' '.join(cmd)}")
        sys.stdout.flush()
        sys.stderr.flush()
        
        try:
            os.execv(bpy.app.binary_path, cmd)
        except OSError as e:
            logger.critical(f"Failed to switch process: {e}")
            sys.exit(1)

    def _register_handler(self):
        if _scheduler_handler_wrapper in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.remove(_scheduler_handler_wrapper)
        bpy.app.handlers.load_post.append(_scheduler_handler_wrapper)

    def _shutdown(self):
        if os.path.exists(self.config.queue_file_path):
            try:
                os.remove(self.config.queue_file_path)
            except: pass
        bpy.ops.wm.quit_blender()
