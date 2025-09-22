# AI Models Directory

This directory contains the AI models for image generation. The structure should match the original DreamFast CLI tool:

```
models/
├── sd15/                     # Stable Diffusion 1.5 models
│   ├── GALFreak.safetensors
│   ├── GALDoll.safetensors
│   └── ...
├── NOOBAIXL/                 # Stable Diffusion XL models
│   ├── DreamAni.safetensors
│   ├── DreamDestiny.safetensors
│   ├── DreamFur.safetensors
│   ├── DreamWeb.safetensors
│   └── LoRA/                 # LoRA adapters for SDXL
│       └── add-detail-xl.safetensors
└── VPRED/                    # V-prediction models
    └── DreamVisor.safetensors
```

## Model Installation

1. **Copy models from original CLI tool:**
```bash
# Copy from your original DreamFast installation
cp -r /Users/bozoegg/Desktop/dreamfast/model/* /Users/bozoegg/Desktop/dreamfast_django/models/
```

2. **Discover models in Django:**
```bash
python manage.py discover_models --model-path /Users/bozoegg/Desktop/dreamfast_django/models
```

## Model Requirements

- Models should be in `.safetensors` format
- Place models in the appropriate architecture directory
- LoRA adapters go in the `LoRA` subdirectory
- Model files will be automatically discovered and registered

## Supported Architectures

- **SD1.5**: Stable Diffusion 1.5 models (512x512 default)
- **SDXL**: Stable Diffusion XL models (1024x1024 default)
- **VPRED**: V-prediction models (512x512 default)
