#!/usr/bin/env python3
"""
Simple SANA-WM inference using diffusers pipeline.
Bypasses complex SANA native dependencies.
"""

import argparse
import torch
from PIL import Image
from diffusers import DiffusionPipeline
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", default="Efficient-Large-Model/SANA-WM_bidirectional")
    parser.add_argument("--image", required=True)
    parser.add_argument("--prompt", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--num_frames", type=int, default=161)
    parser.add_argument("--fps", type=int, default=16)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--steps", type=int, default=60)
    parser.add_argument("--guidance_scale", type=float, default=5.0)
    parser.add_argument("--height", type=int, default=704)
    parser.add_argument("--width", type=int, default=1280)
    
    args = parser.parse_args()
    
    # Load model
    print(f"Loading model: {args.model}")
    pipe = DiffusionPipeline.from_pretrained(
        args.model,
        torch_dtype=torch.bfloat16,
        variant="bf16"
    )
    pipe = pipe.to("cuda")
    
    # Load input image
    print(f"Loading image: {args.image}")
    image = Image.open(args.image).convert("RGB")
    image = image.resize((args.width, args.height))
    
    # Set seed
    generator = torch.Generator(device="cuda").manual_seed(args.seed)
    
    # Generate
    print(f"Generating {args.num_frames} frames...")
    print(f"Prompt: {args.prompt}")
    
    output = pipe(
        prompt=args.prompt,
        image=image,
        num_frames=args.num_frames,
        height=args.height,
        width=args.width,
        num_inference_steps=args.steps,
        guidance_scale=args.guidance_scale,
        generator=generator,
    )
    
    # Save video
    print(f"Saving to: {args.output}")
    frames = output.frames[0]  # Get first (and only) video
    
    # Save as video using imageio
    import imageio
    imageio.mimsave(args.output, frames, fps=args.fps)
    
    print(f"✓ Done! Saved {len(frames)} frames to {args.output}")


if __name__ == "__main__":
    main()
