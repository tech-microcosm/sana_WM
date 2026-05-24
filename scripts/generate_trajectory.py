#!/usr/bin/env python3
"""Generate camera trajectory files for SANA-WM.

Creates .npy files with (F, 4, 4) camera-to-world transformation matrices
for precise camera control during video generation.
"""

import argparse
import numpy as np
from pathlib import Path
from typing import List, Tuple


def rotation_matrix_x(angle_rad: float) -> np.ndarray:
    """Rotation matrix around X axis (pitch)."""
    c, s = np.cos(angle_rad), np.sin(angle_rad)
    return np.array([
        [1.0, 0.0, 0.0],
        [0.0, c, -s],
        [0.0, s, c]
    ], dtype=np.float32)


def rotation_matrix_y(angle_rad: float) -> np.ndarray:
    """Rotation matrix around Y axis (yaw)."""
    c, s = np.cos(angle_rad), np.sin(angle_rad)
    return np.array([
        [c, 0.0, s],
        [0.0, 1.0, 0.0],
        [-s, 0.0, c]
    ], dtype=np.float32)


def create_transform_matrix(position: np.ndarray, rotation: np.ndarray) -> np.ndarray:
    """Create 4x4 camera-to-world transformation matrix."""
    T = np.eye(4, dtype=np.float32)
    T[:3, :3] = rotation
    T[:3, 3] = position
    return T


def smooth_interpolate(waypoints: List[Tuple[float, np.ndarray, np.ndarray]], 
                       num_frames: int) -> np.ndarray:
    """Interpolate camera poses smoothly between waypoints.
    
    Args:
        waypoints: List of (time, position, rotation_matrix)
        num_frames: Total number of frames
        
    Returns:
        (num_frames, 4, 4) array of camera-to-world matrices
    """
    trajectory = np.zeros((num_frames, 4, 4), dtype=np.float32)
    
    for frame_idx in range(num_frames):
        # Find surrounding waypoints
        t = frame_idx / num_frames
        
        # Simple linear interpolation between waypoints
        # TODO: Implement smooth spline interpolation for production use
        
        for i, (wp_time, wp_pos, wp_rot) in enumerate(waypoints[:-1]):
            next_time, next_pos, next_rot = waypoints[i + 1]
            
            if wp_time <= t <= next_time:
                # Interpolation factor
                alpha = (t - wp_time) / (next_time - wp_time)
                
                # Linear position interpolation
                pos = (1 - alpha) * wp_pos + alpha * next_pos
                
                # Rotation interpolation (simple LERP, not SLERP)
                rot = (1 - alpha) * wp_rot + alpha * next_rot
                
                trajectory[frame_idx] = create_transform_matrix(pos, rot)
                break
        else:
            # Use last waypoint
            _, last_pos, last_rot = waypoints[-1]
            trajectory[frame_idx] = create_transform_matrix(last_pos, last_rot)
    
    return trajectory


def generate_mansion_walkthrough(num_frames: int = 961) -> np.ndarray:
    """Generate a pre-defined mansion walk-through trajectory.
    
    Args:
        num_frames: Total frames (default 961 = 60s @ 16fps)
        
    Returns:
        (num_frames, 4, 4) camera-to-world trajectory
    """
    # Define waypoints: (time_fraction, position_xyz, rotation_matrix)
    identity = np.eye(3, dtype=np.float32)
    
    waypoints = [
        # Start at entrance, eye height
        (0.0, np.array([0.0, 1.6, 0.0]), identity),
        
        # Walk forward into foyer
        (0.15, np.array([3.0, 1.6, 0.0]), identity),
        
        # Turn right, look at hallway
        (0.25, np.array([3.0, 1.6, 0.0]), rotation_matrix_y(np.radians(45))),
        
        # Walk down hallway
        (0.40, np.array([6.0, 1.6, -3.0]), rotation_matrix_y(np.radians(90))),
        
        # Turn left into living room
        (0.50, np.array([6.0, 1.6, -3.0]), rotation_matrix_y(np.radians(180))),
        
        # Pan around living room
        (0.65, np.array([8.0, 1.6, -1.0]), rotation_matrix_y(np.radians(270))),
        
        # Walk to kitchen
        (0.80, np.array([10.0, 1.6, -4.0]), rotation_matrix_y(np.radians(180))),
        
        # Final position in kitchen
        (1.0, np.array([12.0, 1.6, -6.0]), rotation_matrix_y(np.radians(135))),
    ]
    
    return smooth_interpolate(waypoints, num_frames)


def main():
    parser = argparse.ArgumentParser(description="Generate SANA-WM camera trajectories")
    parser.add_argument(
        "--type",
        choices=["mansion", "custom"],
        default="mansion",
        help="Trajectory type to generate"
    )
    parser.add_argument(
        "--num_frames",
        type=int,
        default=961,
        help="Number of frames (default: 961 for 60s @ 16fps)"
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=Path("inputs/trajectories/trajectory.npy"),
        help="Output .npy file path"
    )
    
    args = parser.parse_args()
    
    # Create output directory
    args.output.parent.mkdir(parents=True, exist_ok=True)
    
    # Generate trajectory
    if args.type == "mansion":
        print(f"Generating mansion walk-through trajectory ({args.num_frames} frames)...")
        trajectory = generate_mansion_walkthrough(args.num_frames)
    else:
        print("Custom trajectory generation not yet implemented.")
        print("Use action strings in config YAML instead, or extend this script.")
        return
    
    # Save to .npy
    np.save(args.output, trajectory)
    print(f"✓ Saved trajectory to: {args.output}")
    print(f"  Shape: {trajectory.shape}")
    print(f"\nUsage in config:")
    print(f"  video:")
    print(f"    camera_trajectory:")
    print(f"      trajectory_file: {args.output}")


if __name__ == "__main__":
    main()
