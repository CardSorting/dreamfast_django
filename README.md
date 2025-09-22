# DreamFast Django

A Django web application that converts the DreamFast CLI tool into a full-featured web service with API endpoints, user management, and real-time image generation capabilities.

## 🚀 Features

### Core Functionality
- **AI Image Generation**: Stable Diffusion 1.5, SDXL, and V-prediction models
- **Model Hot-Switching**: Dynamic model loading and switching without restart
- **Waifu2x Enhancement**: Modern AI-based image upscaling and denoising
- **Performance Optimization**: GPU acceleration, memory management, attention slicing

### Web Interface
- **REST API**: Full RESTful API with OpenAPI documentation
- **User Management**: User profiles, API keys, and generation history
- **Real-time Processing**: WebSocket support for live task updates
- **Dashboard**: User dashboard with statistics and favorite generations

### CLI Compatibility
- **Management Commands**: Django management commands that mirror the original CLI
- **Legacy API Endpoints**: Backward-compatible endpoints for existing integrations
- **Batch Processing**: Queue-based task processing with Celery

## 📦 Installation

### Prerequisites
- Python 3.8+
- CUDA-compatible GPU (optional, CPU supported)
- Redis (for Celery and caching)
- SQLite (included with Python, no additional setup required)

### Setup

1. **Clone and Install Dependencies**
```bash
cd /Users/bozoegg/Desktop/dreamfast_django
pip install -r requirements.txt
```

2. **Environment Configuration**
```bash
cp env.example .env
# Edit .env with your configuration
```

3. **Database Setup**
```bash
python manage.py makemigrations
python manage.py migrate
python manage.py createsuperuser
```

4. **Discover Models**
```bash
# Point to your model directory from the original CLI tool
python manage.py discover_models --model-path /Users/bozoegg/Desktop/dreamfast/model
```

5. **Setup Pipelines**
```bash
python manage.py setup_pipeline --count 2 --device auto
```

6. **Start Services**
```bash
# Start Celery worker (in separate terminal)
celery -A dreamfast_django worker -l info

# Start Celery beat (in separate terminal)
celery -A dreamfast_django beat -l info

# Start Django development server
python manage.py runserver
```

## 🎯 Usage

### Web Interface
- **Dashboard**: http://localhost:8000/dashboard/
- **API Documentation**: http://localhost:8000/api/docs/
- **Admin Interface**: http://localhost:8000/admin/

### CLI Commands (Django Management)

#### List Available Models
```bash
python manage.py generate_image --list-models
```

#### Generate Image
```bash
python manage.py generate_image \
    --prompt "a beautiful landscape" \
    --model-name "GALFreak" \
    --output "output.png" \
    --width 512 --height 512 \
    --steps 20 --cfg-scale 7.0 \
    --enable-waifu2x \
    --waifu2x-scale 2.0
```

### REST API

#### Generate Image
```bash
curl -X POST http://localhost:8000/api/generate/ \
    -H "Content-Type: application/json" \
    -H "Authorization: Bearer YOUR_API_KEY" \
    -d '{
        "prompt": "a beautiful landscape",
        "model_name": "GALFreak",
        "width": 512,
        "height": 512,
        "steps": 20,
        "cfg_scale": 7.0,
        "enable_waifu2x": true,
        "waifu2x_scale": 2.0
    }'
```

#### Check Task Status
```bash
curl http://localhost:8000/api/task/TASK_ID/
```

#### List Models
```bash
curl http://localhost:8000/api/models/
```

### Python SDK Example

```python
import requests

# Generate image
response = requests.post('http://localhost:8000/api/generate/', json={
    'prompt': 'a beautiful landscape',
    'model_name': 'GALFreak',
    'width': 512,
    'height': 512,
    'steps': 20,
    'cfg_scale': 7.0,
    'enable_waifu2x': True,
    'waifu2x_scale': 2.0
}, headers={'Authorization': 'Bearer YOUR_API_KEY'})

task_data = response.json()
task_id = task_data['task_id']

# Check status
status_response = requests.get(f'http://localhost:8000/api/task/{task_id}/')
status_data = status_response.json()

if status_data['status'] == 'completed':
    print(f"Image URL: {status_data['output_url']}")
```

## 🏗️ Architecture

### Django Apps

- **`models`**: AI model management and configuration
- **`diffusion`**: Diffusion pipeline management and services
- **`processing`**: Task processing, queue management, and waifu2x services
- **`api`**: REST API endpoints, authentication, and user management

### Key Components

1. **DiffusionService**: Core image generation service (adapted from CLI tool)
2. **Waifu2xService**: Modern AI-based image enhancement
3. **ProcessingService**: Task management and queue processing
4. **APIKeyAuthentication**: Custom API key authentication
5. **Celery Integration**: Asynchronous task processing

### Database Models

- **AIModel**: AI model metadata and configurations
- **ProcessingTask**: Image generation tasks
- **DiffusionPipeline**: Pipeline instances and state
- **APIKey**: API authentication and rate limiting
- **UserProfile**: User preferences and settings

## ⚙️ Configuration

### Environment Variables

Key configuration options in `.env`:

```bash
# Django Settings
SECRET_KEY=your-secret-key
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1

# Database
DATABASE_URL=sqlite:///db.sqlite3  # SQLite database

# Redis
REDIS_URL=redis://localhost:6379/1
CELERY_BROKER_URL=redis://localhost:6379/0

# DreamFast Configuration
MODEL_BASE_PATH=/path/to/models
OUTPUT_PATH=/path/to/output
DEFAULT_DEVICE=auto
ENABLE_GPU=True
MAX_CONCURRENT_TASKS=4
WAI2X_ENABLED=True
```

### Model Configuration

Models are automatically discovered and registered. You can also manually configure:

- **Recommended Resolutions**: Pre-defined resolution presets
- **CFG Scale Ranges**: Guidance scale recommendations
- **Sampler Preferences**: Supported samplers per architecture
- **LoRA Adapters**: Additional model enhancements

## 🔧 Development

### Project Structure
```
dreamfast_django/
├── dreamfast_django/          # Django project settings
├── models/                    # AI model management
├── diffusion/                 # Diffusion pipeline services
├── processing/                # Task processing and waifu2x
├── api/                       # REST API and authentication
├── templates/                 # HTML templates
├── static/                    # Static files
├── media/                     # Generated images
├── logs/                      # Application logs
└── requirements.txt           # Python dependencies
```

### Adding New Models

1. Place model files in the configured model directory
2. Run model discovery: `python manage.py discover_models`
3. Models are automatically registered with appropriate configurations

### Custom Waifu2x Methods

The system supports multiple waifu2x methods:
- **modern_ai**: Real-ESRGAN + GFPGAN (highest quality)
- **edge_directed**: Edge-preserving interpolation
- **texture_synthesis**: Texture-aware upscaling
- **hybrid**: Combined approaches

### API Rate Limiting

Configure rate limits per API key:
- Requests per hour
- Requests per day
- Concurrent task limits

## 🚀 Deployment

### Production Setup

1. **Database Setup**:
```bash
# SQLite is used by default - no additional setup required
# The database file will be created automatically at db.sqlite3
```

2. **Configure Redis**:
```bash
REDIS_URL=redis://your-redis-server:6379/0
```

3. **Set Production Settings**:
```bash
DEBUG=False
ALLOWED_HOSTS=yourdomain.com
SECRET_KEY=your-production-secret
```

4. **Use Gunicorn**:
```bash
pip install gunicorn
gunicorn dreamfast_django.wsgi:application
```

5. **Setup Celery**:
```bash
# Use systemd or supervisor for production
celery -A dreamfast_django worker --detach
celery -A dreamfast_django beat --detach
```

### Docker Deployment

```dockerfile
FROM python:3.9-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
RUN python manage.py collectstatic --noinput
RUN python manage.py migrate

EXPOSE 8000
CMD ["gunicorn", "dreamfast_django.wsgi:application", "--bind", "0.0.0.0:8000"]
```

## 📊 Monitoring

### Health Checks
- **System Health**: `/api/health/`
- **Pipeline Status**: Check pipeline readiness
- **Queue Status**: Monitor task queue
- **Model Availability**: Verify model loading

### Logging
- **Application Logs**: `logs/django.log`
- **DreamFast Logs**: `logs/dreamfast.log`
- **Processing Logs**: Task-specific logging
- **API Logs**: Request/response logging

### Metrics
- **Task Statistics**: Processing times, success rates
- **Model Performance**: Loading times, memory usage
- **User Activity**: Generation counts, API usage
- **System Resources**: Memory, GPU utilization

## 🔄 Migration from CLI Tool

### Compatibility
- **Management Commands**: Drop-in replacement for CLI
- **API Endpoints**: Legacy endpoints maintain compatibility
- **Model Discovery**: Automatic model registration
- **Configuration**: Preserves original model settings

### Migration Steps
1. **Install Django Version**: Follow installation steps above
2. **Copy Models**: Point to existing model directory
3. **Run Discovery**: `python manage.py discover_models`
4. **Test Generation**: Verify image generation works
5. **Update Integrations**: Switch to REST API endpoints

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests
5. Submit a pull request

## 📄 License

This project is licensed under the MIT License - see the original CLI tool for details.

## 🙏 Acknowledgments

- **Original DreamFast CLI Tool**: William Cruz and Claude Sonnet
- **Stability AI**: For Stable Diffusion models
- **Hugging Face**: For Diffusers library
- **Real-ESRGAN Team**: For super-resolution models
- **Django Community**: For the excellent web framework

---

*This Django conversion maintains full compatibility with the original CLI tool while adding powerful web interface capabilities, user management, and scalable architecture.*
