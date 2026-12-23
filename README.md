# Engineering Learning Book

Read it here: https://asavchenkodev.github.io/tools/book/index.html

This is my personal engineering book: plain-language chapters with diagrams, small experiments and interview questions on topics from math and C++ to computer vision, automotive cameras and machine learning.
I use it to learn how things actually work at the right level of detail and to refresh topics before interviews.

![A chapter of the book](docs/screenshot.jpg)

## Publish

Every push to `main` builds the book and deploys it to GitHub Pages (`.github/workflows/deploy.yml`).
One-time setup: in the repo on GitHub, open Settings > Pages and set Source to "GitHub Actions".

Before you push, run the build on your computer. It also checks image licences and private words:

```
python3 book/tools/publish.py
python3 -m http.server -d site
```

The private word list is only on your computer, so GitHub cannot check it.
