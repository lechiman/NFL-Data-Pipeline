# Deployment Guide

This guide covers deploying the Sports Analytics Platform to production.

## Prerequisites

- GitHub repository with code
- Vercel account (for frontend)
- Docker registry access (for backend)
- MySQL hosting (e.g., PlanetScale, AWS RDS, DigitalOcean)
- Upstash Redis account
- Sentry account (optional but recommended)

## Environment Configuration

### Frontend (Vercel)

1. **Connect Repository to Vercel**

   - Import project from GitHub
   - Set root directory to `web/`
   - Framework preset: Next.js

2. **Environment Variables**

   ```env
   NEXT_PUBLIC_API_URL=https://api.yourdomain.com
   NEXT_PUBLIC_SENTRY_DSN=your-sentry-dsn
   SENTRY_DSN=your-sentry-dsn
   NODE_ENV=production
   ```

3. **Build Settings**
   - Build command: `npm run build`
   - Output directory: `.next`
   - Install command: `npm ci`

### Backend (Docker/Cloud)

1. **Environment Variables**

   ```env
   ENVIRONMENT=production
   DEBUG=false
   DATABASE_URL=mysql+pymysql://user:pass@host:3306/dbname
   REDIS_URL=your-upstash-redis-url
   UPSTASH_REDIS_URL=your-upstash-redis-url
   UPSTASH_REDIS_TOKEN=your-upstash-token
   CORS_ORIGINS=https://yourdomain.com
   SENTRY_DSN=your-api-sentry-dsn
   SECRET_KEY=your-production-secret-key
   JWT_SECRET=your-production-jwt-secret
   ```

2. **Build Docker Image**

   ```bash
   docker build -t sports-analytics-api:latest ./api
   ```

3. **Push to Registry**
   ```bash
   docker tag sports-analytics-api:latest registry.example.com/sports-analytics-api:latest
   docker push registry.example.com/sports-analytics-api:latest
   ```

## Database Setup (Neon)

1. **Create Neon Project**

   - Sign up at [neon.tech](https://neon.tech)
   - Create new project
   - Copy connection string

2. **Configure MySQL**

   - Set up database with UTF-8 encoding
   - Configure connection pooling
   - Set up backups

3. **Run Migrations**
   ```bash
   cd api
   export DATABASE_URL=mysql+pymysql://user:pass@host:3306/dbname
   alembic upgrade head
   ```

## Redis Setup (Upstash)

1. **Create Upstash Database**

   - Sign up at [upstash.com](https://upstash.com)
   - Create new Redis database
   - Copy UPSTASH_REDIS_URL and UPSTASH_REDIS_TOKEN

2. **Configure in Application**
   - Add to environment variables
   - Update connection strings

## Monitoring (Sentry)

1. **Create Sentry Projects**

   - Create two projects: one for web, one for API
   - Copy DSN for each project

2. **Configure Web**

   - Add NEXT_PUBLIC_SENTRY_DSN to Vercel environment variables
   - Sentry will auto-instrument via @sentry/nextjs

3. **Configure API**
   - Add SENTRY_DSN to API environment variables
   - Already configured in `api/main.py`

## CI/CD Pipeline

### GitHub Actions

The project includes CI/CD workflows:

1. **CI Workflow** (`.github/workflows/ci.yml`)

   - Runs on every PR and push
   - Lints, type checks, and tests all code
   - Must pass before merging

2. **Preview Deploy** (`.github/workflows/preview-deploy.yml`)
   - Deploys preview for every PR
   - Requires Vercel secrets in GitHub

### Required GitHub Secrets

Add these to your repository settings:

```
VERCEL_TOKEN
VERCEL_ORG_ID
VERCEL_PROJECT_ID
```

## Deployment Steps

### Initial Deployment

1. **Set up infrastructure**

   - Create Neon database
   - Create Upstash Redis
   - Create Sentry projects

2. **Configure Vercel**

   - Import repository
   - Set environment variables
   - Deploy

3. **Deploy API**

   - Build Docker image
   - Deploy to your cloud provider
   - Run migrations

4. **Verify Deployment**
   - Check frontend: https://yourdomain.com
   - Check API health: https://api.yourdomain.com/healthz
   - Monitor Sentry for errors

### Continuous Deployment

- **Frontend**: Automatic via Vercel

  - Main branch → Production
  - Other branches → Preview deployments

- **Backend**: Manual or CI/CD
  - Build new Docker image
  - Push to registry
  - Update deployment

## Rollback Procedure

### Frontend (Vercel)

1. Go to Vercel dashboard
2. Select previous deployment
3. Click "Promote to Production"

### Backend

1. Deploy previous Docker image tag
2. If database changes: rollback migration
   ```bash
   alembic downgrade -1
   ```

## Health Checks

- **API**: `GET /healthz` should return 200
- **Frontend**: Should load without errors
- **Database**: Check connection and query performance
- **Redis**: Check connection and latency

## Scaling

### Frontend

- Automatically scaled by Vercel
- No additional configuration needed

### Backend

- Scale horizontally by adding more containers
- Use load balancer for distribution
- Monitor CPU/memory usage

### Database

- Neon automatically handles scaling
- Monitor connection pool usage
- Consider read replicas for heavy loads

## Monitoring and Alerts

- **Sentry**: Error tracking and performance monitoring
- **Vercel Analytics**: Frontend performance metrics
- **Application Logs**: Check Docker logs for backend
- **Database Metrics**: Monitor via Neon dashboard
- **Redis Metrics**: Monitor via Upstash dashboard

## Backup and Recovery

### Database

- Neon provides automatic backups
- Export data regularly for additional safety
- Test recovery procedures

### Application

- Code is in Git (source of truth)
- Environment variables in secure storage
- Document manual configuration steps

## Security Checklist

- [ ] All secrets are in environment variables (not in code)
- [ ] HTTPS enabled for all endpoints
- [ ] CORS properly configured
- [ ] Rate limiting enabled
- [ ] Database connections secured
- [ ] Sentry configured to not log sensitive data
- [ ] Dependencies regularly updated
- [ ] Security headers configured

## Support

For deployment issues:

1. Check application logs
2. Review Sentry errors
3. Verify environment variables
4. Test database/Redis connectivity
5. Open an issue on GitHub
