# R18 paired CPU research (NOT RUN)

This notebook is separate from competition M34. R04 remains baseline.
The source ZIP is reproducible from immutable source1571519 and is not
stored twice in Git. From this repository with a suitable Python environment:

```powershell
git archive --format=zip --output=r18-source.zip.bin 1571519cea4181e843588b0c69cd592beb516a91
```

Expected SHA256: fe68953884f6f1f23fa354222ce874e79715af37b78620dba3048d6ca9e0c4b4.
Use LF checkout/archive and verify hash before upload. See R18_KAGGLE_GUIDE.md.
Do not launch full before the declared pilot gates pass. Default package cap
is14400s; when authorized for the deadline, set actualMAX_WALL_SECONDS=7200.
