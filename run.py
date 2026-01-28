import sys
import os
import logging

# Ensure the package is importable
current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
if parent_dir not in sys.path:
    sys.path.append(parent_dir)

# Configure Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s',
    datefmt='%H:%M:%S'
)

# Now we can import from our package
try:
    from retarget.config import parse_args
    from retarget.scheduler import Scheduler
except ImportError as e:
    # If standard import fails (e.g. naming conflicts), try modifying path again or debug
    print(f"!!! Import Error: {e}")
    print(f"sys.path: {sys.path}")
    sys.exit(1)

def main():
    print("\n>>> Blender Batch Retargeting System v2.0 <<<")
    
    # 1. Parse Arguments
    config = parse_args()
    
    # 2. Initialize Scheduler
    scheduler = Scheduler(config)
    
    # 3. Start Bootstrap
    scheduler.bootstrap()

if __name__ == "__main__":
    main()
