# Dependency Management Guide

This project uses **pip-tools** for reproducible dependency management. All package versions are pinned to ensure the project can be run reliably even after 5-10 years.

## File Structure

- `requirements.in` - Top-level dependencies (edit this file)
- `requirements.txt` - Fully pinned dependencies with all transitive dependencies (auto-generated, **DO NOT EDIT MANUALLY**)
- `.python-version` - Python version used for this project (3.12.10)

## Package Versions & LTS Status (Updated January 2026)

### Core Framework
- **Django 5.2.10** - **LTS (Long Term Support)** - Supported until April 2028
  - Django 4.2 LTS ended extended support in April 2026
  - Django 5.2 LTS is the current LTS version
- **djangorestframework 3.16.1** - Latest stable, actively maintained
- **djangorestframework-simplejwt 5.5.1** - Latest stable, actively maintained

### Supporting Packages
- **django-cors-headers 4.9.0** - Latest stable, actively maintained
- **psycopg2-binary 2.9.11** - Latest stable PostgreSQL adapter
- **python-decouple 3.8** - Stable environment variable management (latest version)

### Development Tools
- **pip-tools 7.4.1** - Dependency compilation tool

## How to Use

### Initial Setup
```bash
pip install -r requirements.txt
```

### Adding a New Package
1. Add the package to `requirements.in`:
   ```bash
   echo "package-name==x.y.z" >> requirements.in
   ```

2. Regenerate `requirements.txt`:
   ```bash
   pip-compile requirements.in --output-file requirements.txt
   ```

3. Install the new dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Updating Packages
1. Update version in `requirements.in`
2. Regenerate `requirements.txt`:
   ```bash
   pip-compile requirements.in --output-file requirements.txt --upgrade
   ```
3. Test your application thoroughly
4. Install updated dependencies:
   ```bash
   pip install -r requirements.txt
   ```

### Updating All Packages to Latest Versions
```bash
pip-compile requirements.in --output-file requirements.txt --upgrade-package package-name
```

## Why pip-tools?

1. **Reproducibility**: All transitive dependencies are pinned
2. **Security**: Easy to audit all dependencies
3. **Long-term Support**: Exact versions ensure project works years later
4. **Clear Separation**: `requirements.in` for your dependencies, `requirements.txt` for everything

## Python Version

This project uses **Python 3.12.10**. Ensure you're using this version:
```bash
python --version  # Should show Python 3.12.10
```

## Notes

- **Never edit `requirements.txt` manually** - it's auto-generated
- Always test after updating dependencies
- Keep `requirements.in` clean and well-documented
- For production, consider using Docker to lock the entire environment
