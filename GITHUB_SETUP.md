# GitHub Setup Instructions

## Step 1: Create GitHub Repository

1. Go to https://github.com/new
2. Choose a repository name (e.g., "computer-science-ia" or "interactive-wall")
3. Make it **Public** (so your teacher can view it) or **Private** (if you prefer)
4. **DO NOT** check "Add a README file" or "Add .gitignore" (we already have these)
5. Click "Create repository"

## Step 2: Connect Local Repository to GitHub

After creating the repository, GitHub will show you commands. Run these in your terminal:

### If you haven't renamed your branch to 'main':
```bash
git branch -M main
```

### Add the remote repository (replace YOUR_USERNAME and REPO_NAME):
```bash
git remote add origin https://github.com/YOUR_USERNAME/REPO_NAME.git
```

### Push your code to GitHub:
```bash
git push -u origin main
```

## Step 3: Verify

1. Go to your GitHub repository page
2. You should see all your files there
3. Share the repository URL with your teacher

## Future Updates

Whenever you make changes to your code:

```bash
git add .
git commit -m "Description of your changes"
git push
```

## Troubleshooting

### If you get authentication errors:
- GitHub now requires a Personal Access Token instead of password
- Go to: Settings → Developer settings → Personal access tokens → Tokens (classic)
- Generate a new token with `repo` permissions
- Use the token as your password when pushing

### If you need to change the remote URL:
```bash
git remote set-url origin https://github.com/YOUR_USERNAME/REPO_NAME.git
```

