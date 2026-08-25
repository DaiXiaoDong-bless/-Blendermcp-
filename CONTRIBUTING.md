# Contributing to Blender BIM FBX Optimizer

Thank you for your interest in contributing! This document covers everything you need to get started.

## Quick Start

1. Fork the repository
2. Clone your fork:
   ```bash
   git clone https://github.com/<your-username>/blender-bim-fbx-optimize.git
   cd blender-bim-fbx-optimize
   ```
3. Create a feature branch:
   ```bash
   git checkout -b feature/my-new-feature
   ```
4. Make changes and test with `sample_test.fbx`
5. Commit with clear messages:
   ```bash
   git commit -m "feat: add GLB export support"
   ```
6. Push and create a pull request

## Commit Message Convention

Use [Conventional Commits](https://www.conventionalcommits.org/):

| Type | Usage |
|------|-------|
| `feat:` | New feature |
| `fix:` | Bug fix |
| `docs:` | Documentation only |
| `refactor:` | Code refactoring |
| `test:` | Test additions |
| `chore:` | Maintenance tasks |

Examples:
```
feat: add GLB/glTF export format support
fix: vertex welding crash on meshes with 0 vertices
docs: add Chinese README translation
```

## Code Style

- Python: PEP 8 (enforced by CI via `ruff`)
- Max line length: 120 characters
- Use type hints where possible
- Functions should have docstrings if logic is non-obvious

## Testing

### Manual Testing
1. Import `sample_test.fbx` into Blender
2. Run the pipeline with default config
3. Verify output file is generated
4. Check `_result.json` for valid metrics

### Test Checklist
- [ ] Pipeline completes without errors
- [ ] Output FBX is valid (re-importable in Blender)
- [ ] JSON report shows `status: SUCCESS`
- [ ] HP objects retain original triangle count
- [ ] No `warnings` in JSON report (or expected warnings only)

## Project Structure

```
blender-bim-fbx-optimize/
├── blender_optimize_template.py   # Core pipeline (edit CONFIG section)
├── cli/                           # Command-line interface
├── blender_addon/                 # Blender addon packaging
├── config_demo.json               # Example configurations
├── skills/                        # AI Skill definitions
├── docs/                          # Documentation and assets
├── sample_test.fbx                # Test model
└── .github/                       # CI, issue templates
```

## Areas for Contribution

### High Priority
- **Test suite** - Automated tests that run in CI
- **Performance** - Optimize bmesh operations for large meshes
- **Batch processing** - Process multiple FBX files in one run
- **Texture optimization** - Resize/compress textures during export

### Medium Priority
- **LOD generation** - Generate multiple detail levels
- **Multi-language UI** - Localize addon panel for non-English users
- **Presets system** - Save/load custom config presets

### Documentation
- **Tutorials** - Step-by-step guides for different use cases
- **Video demos** - Short demo videos for README
- **Translations** - README in other languages (Japanese, Korean, Spanish)

## Pull Request Process

1. Ensure CI passes (lint, structure checks)
2. Test with `sample_test.fbx`
3. Update CHANGELOG.md if applicable
4. Link any related issues
5. Request review

## Code of Conduct

Be respectful and constructive. Focus on the code, not the person. Help newcomers and answer questions patiently.
