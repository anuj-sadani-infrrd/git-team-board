# Security Guide

This document outlines the security features and best practices for the Git Dashboard project.

## 🔒 Security Features

### Pre-commit Security Hook

The project includes a pre-commit hook that automatically checks for sensitive information before each commit:

- **GitHub Tokens**: Detects actual GitHub tokens (ghp_, gho_, ghu_, ghs_, ghr_)
- **AWS Credentials**: Detects AWS access keys (AKIA...)
- **Private Keys**: Detects private key files and certificates
- **Large Files**: Warns about files larger than 10MB

### Gitignore Protection

The `.gitignore` file is configured to exclude:

- Environment files (`.env`, `.env.local`, etc.)
- Local configuration files (`config.local.yaml`, `*.local.yaml`)
- Secret files and certificates (`*.key`, `*.pem`, `*.crt`)
- Build artifacts and cache files
- IDE and editor files

## 🛡️ Best Practices

### 1. Token Management

**❌ Never do this:**
```yaml
# config.yaml
github_token: "ghp_actual_token_here"
```

**✅ Do this instead:**
```bash
# Use environment variables
export GITHUB_TOKEN="ghp_actual_token_here"
python main.py
```

### 2. Configuration Files

**❌ Never commit:**
- `config.yaml` with real tokens
- `.env` files with secrets
- Local configuration files

**✅ Safe to commit:**
- `config.example.yaml` (template with placeholders)
- `README.md` (documentation)
- Code files with placeholder text

### 3. Token Scopes

Use tokens with minimal required permissions:
- `repo` - Repository access
- `read:org` - Organization read access
- `read:user` - User profile read access

### 4. Regular Token Rotation

- Rotate GitHub tokens every 90 days
- Use fine-grained tokens when possible
- Monitor token usage and revoke unused tokens

## 🚨 Security Alerts

### Pre-commit Hook Triggers

The pre-commit hook will prevent commits if it detects:

1. **Actual GitHub tokens** (36-character tokens starting with ghp_, gho_, etc.)
2. **AWS access keys** (16-character keys starting with AKIA)
3. **Private key files** (files containing "-----BEGIN PRIVATE KEY-----")
4. **Large files** (>10MB)

### Bypassing Security Checks

**Only use this if you're absolutely sure:**
```bash
git commit --no-verify -m "Your commit message"
```

**Warning**: This bypasses all security checks. Only use when you're certain there are no security issues.

## 🔧 Configuration Security

### Environment Variables (Recommended)

```bash
# Set your token as an environment variable
export GITHUB_TOKEN="ghp_your_actual_token_here"
export GITHUB_PORT="8000"
export GITHUB_REFRESH_INTERVAL="300"

# Run the application
python main.py
```

### Configuration File (Use with Caution)

1. Copy the template:
   ```bash
   cp config.example.yaml config.yaml
   ```

2. Edit `config.yaml` with your settings
3. **Never commit this file** - it's already in `.gitignore`

## 🐛 Troubleshooting Security Issues

### Pre-commit Hook Failing

If the pre-commit hook is failing:

1. **Check for actual tokens**: Look for real GitHub tokens in your files
2. **Remove sensitive data**: Delete or move sensitive files
3. **Use environment variables**: Replace hardcoded tokens with env vars
4. **Check file size**: Ensure no files are larger than 10MB

### False Positives

If you're getting false positives:

1. **Documentation**: The hook excludes `README.md` and `config.example.yaml`
2. **Placeholder text**: Text like "your_github_token_here" is ignored
3. **Legitimate use**: If you need to commit sensitive data for testing, use `--no-verify`

## 📋 Security Checklist

Before committing code:

- [ ] No hardcoded tokens or secrets
- [ ] No private keys or certificates
- [ ] No large files (>10MB)
- [ ] Configuration uses environment variables
- [ ] Sensitive files are in `.gitignore`
- [ ] Pre-commit hook passes

## 🆘 Security Incidents

If you accidentally commit sensitive data:

1. **Immediate action**: Revoke the exposed token immediately
2. **Remove from history**: Use `git filter-branch` or BFG Repo-Cleaner
3. **Force push**: Update the remote repository
4. **Notify team**: Inform team members about the incident
5. **Create new token**: Generate a new token with proper permissions

## 📞 Security Contact

For security issues or questions:

1. Check this documentation first
2. Review the troubleshooting section
3. Open an issue in the repository
4. Contact the project maintainers

---

**Remember**: Security is everyone's responsibility. When in doubt, err on the side of caution! 