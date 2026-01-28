import bpy
import os
import math
import logging

logger = logging.getLogger(__name__)

class RetargetEngine:
    def __init__(self, config):
        self.config = config

    def process_job(self, fbx_path, output_path):
        """
        Main execution flow for a single job.
        Returns True if successful, False otherwise.
        """
        logger.info(f"Processing FBX: {os.path.basename(fbx_path)}")
        
        # 0. State Snapshot (for cleanup)
        initial_objects = set(bpy.context.scene.objects)
        initial_actions = set(bpy.data.actions)

        # 1. Import FBX
        try:
            bpy.ops.import_scene.fbx(filepath=fbx_path, automatic_bone_orientation=True)
        except Exception as e:
            logger.error(f"FBX Import Failed: {e}")
            return False

        # Identify imported objects
        final_objects = set(bpy.context.scene.objects)
        imported_objects = final_objects - initial_objects
        
        # 2. Find Source Armature
        source_armature = self._find_armature(imported_objects)
        if not source_armature:
            logger.error("No source armature found in imported FBX.")
            self._cleanup_objects(imported_objects)
            return False

        # 3. Locate Target Armatures (Existing in the scene)
        # We assume any armature that existed before import is a target
        target_armatures = [obj for obj in initial_objects if obj.type == 'ARMATURE']
        
        if not target_armatures:
            logger.warning("No target armatures found in the scene. Nothing to retarget.")
            self._cleanup_objects(imported_objects)
            return False

        # 4. Pre-process Source
        self._clean_bone_names(source_armature)
        self._apply_source_rotation(source_armature)

        # 5. Execute Retargeting for each target
        success_any = False
        frame_range = self._get_frame_range(source_armature)

        for target in target_armatures:
            if target == source_armature: continue
            
            logger.info(f"Targeting rig: {target.name}")
            try:
                self._run_arp_retarget(source_armature, target, frame_range)
                success_any = True
            except Exception as e:
                logger.error(f"Retargeting failed on {target.name}: {e}")
        
        # 6. Save Result (if at least one success)
        if success_any:
            logger.info(f"Saving to: {os.path.basename(output_path)}")
            try:
                bpy.ops.wm.save_as_mainfile(filepath=output_path, check_existing=False, copy=True)
            except Exception as e:
                logger.error(f"Save failed: {e}")

        # 7. Cleanup
        # Remove imported objects
        self._cleanup_objects(imported_objects)
        
        # Remove generated actions that are unused
        self._cleanup_unused_actions(initial_actions)
        
        return success_any

    def _find_armature(self, objects):
        """Finds the first armature in a list of objects."""
        for obj in objects:
            if obj.type == 'ARMATURE':
                return obj
        return None

    def _clean_bone_names(self, armature):
        """Removes namespaces like 'Namespace:Bone' convert to 'Bone'."""
        bpy.context.view_layer.objects.active = armature
        bpy.ops.object.mode_set(mode='EDIT')
        for bone in armature.data.edit_bones:
            if ":" in bone.name:
                bone.name = bone.name.split(":")[-1]
        bpy.ops.object.mode_set(mode='OBJECT')

    def _apply_source_rotation(self, armature):
        rot = self.config.source_rotation
        if rot == (0, 0, 0):
            return
        
        armature.rotation_mode = 'XYZ'
        armature.rotation_euler[0] = math.radians(rot[0])
        armature.rotation_euler[1] = math.radians(rot[1])
        armature.rotation_euler[2] = math.radians(rot[2])
        
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT')
        armature.select_set(True)
        bpy.context.view_layer.objects.active = armature
        bpy.ops.object.transform_apply(rotation=True)

    def _get_frame_range(self, armature):
        fs, fe = bpy.context.scene.frame_start, bpy.context.scene.frame_end
        if armature.animation_data and armature.animation_data.action:
            fs = int(armature.animation_data.action.frame_range[0])
            fe = int(armature.animation_data.action.frame_range[1])
        return fs, fe

    def _run_arp_retarget(self, source, target, frame_range):
        """Invokes Auto-Rig Pro operators."""
        # Deselect all, select target
        bpy.ops.object.mode_set(mode='OBJECT')
        bpy.ops.object.select_all(action='DESELECT')
        target.select_set(True)
        bpy.context.view_layer.objects.active = target
        
        # ARP Context Setup
        bpy.context.scene.source_rig = source.name
        bpy.context.scene.target_rig = target.name
        
        # ARP Pipeline
        # 1. Build Bones List
        bpy.ops.arp.build_bones_list()
        
        # 2. Load Preset
        try:
            bpy.ops.arp.import_config_preset(preset_name=self.config.preset_name)
        except Exception as e:
            logger.warning(f"Preset loading warning: {e}")

        # 3. Auto Scale & Redefine Rest Pose
        try: bpy.ops.arp.auto_scale()
        except: pass
        
        bpy.ops.arp.redefine_rest_pose()
        bpy.ops.arp.save_pose_rest()
        
        # 4. Retarget
        fs, fe = frame_range
        bpy.ops.arp.retarget(frame_start=fs, frame_end=fe)

    def _cleanup_objects(self, objects):
        """Removes a list of objects from the scene."""
        if bpy.context.active_object and bpy.context.active_object.mode != 'OBJECT':
            bpy.ops.object.mode_set(mode='OBJECT')
            
        for obj in objects:
            try:
                if obj.name in bpy.data.objects:
                    bpy.data.objects.remove(obj, do_unlink=True)
            except:
                pass

    def _cleanup_unused_actions(self, initial_actions):
        """Removes actions that were created during this process but are not used by targets."""
        current_actions = set(bpy.data.actions)
        new_actions = current_actions - initial_actions
        
        # Actions used by current scene objects (our target files)
        used_actions = set()
        for obj in bpy.context.scene.objects:
            if obj.animation_data and obj.animation_data.action:
                used_actions.add(obj.animation_data.action)
        
        for act in new_actions:
            if act not in used_actions:
                try:
                    bpy.data.actions.remove(act)
                except:
                    pass

    def final_session_cleanup(self):
        """
        Aggressive cleanup called between jobs/loops to prevent bloating.
        """
        # Purge orphans recursively
        for _ in range(3):
            bpy.ops.outliner.orphans_purge(do_local_ids=True, do_linked_ids=True, do_recursive=True)
