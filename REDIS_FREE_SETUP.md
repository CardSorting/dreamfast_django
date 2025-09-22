# Redis-Free Setup Guide

This guide explains how to run DreamFast Django without Redis dependencies.

## Overview

The project has been configured to work without Redis by using the following alternatives:

1. **Celery**: Database backend instead of Redis broker
2. **Caching**: Database cache backend instead of Redis cache
3. **WebSockets**: In-memory channel layer instead of Redis channels

## Setup Instructions

### 1. Install Dependencies

```bash
# Install without Redis dependencies
pip install -r requirements.txt
```

The following Redis-related packages have been removed:
- `redis>=4.5.0`
- `channels-redis>=4.1.0`
- `django-redis>=5.2.0`

### 2. Database Setup

```bash
# Run migrations
python manage.py migrate

# Set up database cache table
python manage.py setup_cache
```

### 3. Environment Configuration

Copy the example environment file and configure:

```bash
cp env.example .env
```

The `.env` file now uses database backends:

```env
# Celery Configuration (Database Backend - No Redis Required)
CELERY_BROKER_URL=db+sqlite:///db.sqlite3
CELERY_RESULT_BACKEND=db+sqlite:///db.sqlite3

# Celery database backend configuration
# Using SQLite for all environments - no additional configuration needed
```

### 4. Start the Application

```bash
# Start Django development server
python manage.py runserver

# In another terminal, start Celery worker
celery -A dreamfast_django worker --loglevel=info

# In another terminal, start Celery beat (for scheduled tasks)
celery -A dreamfast_django beat --loglevel=info
```

## Configuration Details

### Celery Configuration

- **Broker**: Uses Django database as message broker
- **Result Backend**: Uses Django database to store task results
- **Scheduler**: Uses `django_celery_beat` with database scheduler

### Cache Configuration

- **Backend**: `django.core.cache.backends.db.DatabaseCache`
- **Location**: `cache_table` (created by `setup_cache` command)
- **Sessions**: Stored in cache (database-backed)

### WebSocket Configuration

- **Backend**: `channels.layers.InMemoryChannelLayer`
- **Limitation**: Only works with single Django instance
- **Production**: Consider upgrading to Redis or database channel layer

## Performance Considerations

### Database Backend vs Redis

**Advantages:**
- No external dependencies
- Works in any environment
- Data persistence
- Easy to backup and restore

**Disadvantages:**
- Slower than Redis for high-frequency operations
- Database load increases
- Not suitable for high-concurrency scenarios

### Recommendations

**Development/Testing:**
- Current setup is perfect
- No additional configuration needed

**Production (Low-Medium Load):**
- Current setup works well
- Monitor database performance
- Consider connection pooling

**Production (High Load):**
- Upgrade to Redis when available
- Consider message queue alternatives (RabbitMQ, etc.)
- Optimize SQLite with proper indexing and WAL mode

## Troubleshooting

### Common Issues

1. **Cache table not found**
   ```bash
   python manage.py setup_cache
   ```

2. **Celery tasks not processing**
   - Ensure Celery worker is running
   - Check database connectivity
   - Verify `CELERY_BROKER_URL` configuration

3. **WebSocket connections failing**
   - In-memory layer only works with single instance
   - For multiple instances, upgrade to Redis or database channel layer

### Monitoring

```bash
# Check Celery status
celery -A dreamfast_django inspect active

# Check cache status
python manage.py shell
>>> from django.core.cache import cache
>>> cache.set('test', 'value')
>>> cache.get('test')
```

## Migration Back to Redis (Optional)

If Redis becomes available later, you can easily migrate back:

1. Install Redis packages:
   ```bash
   pip install redis channels-redis django-redis
   ```

2. Update settings.py:
   ```python
   CELERY_BROKER_URL = 'redis://localhost:6379/0'
   CELERY_RESULT_BACKEND = 'redis://localhost:6379/0'
   
   CACHES = {
       'default': {
           'BACKEND': 'django.core.cache.backends.redis.RedisCache',
           'LOCATION': 'redis://localhost:6379/2',
       }
   }
   
   CHANNEL_LAYERS = {
       'default': {
           'BACKEND': 'channels_redis.core.RedisChannelLayer',
           'CONFIG': {
               "hosts": [("127.0.0.1", 6379)],
           },
       },
   }
   ```

3. Update environment variables in `.env`

## Support

This Redis-free setup maintains full functionality while removing external dependencies. All core features including:

- ✅ Image generation and processing
- ✅ Background task processing
- ✅ WebSocket support
- ✅ Caching and sessions
- ✅ API endpoints

Should work exactly as before, just with database backends instead of Redis.
