import csv, statistics, typer
app = typer.Typer()
@app.command()
def main(path: str, column: str):
    """Print count, mean and median of a numeric CSV column."""
    with open(path, newline="") as f:
        vals = [float(r[column]) for r in csv.DictReader(f)]
    typer.echo(f"n={len(vals)} mean={statistics.fmean(vals):.2f} median={statistics.median(vals):.2f}")
