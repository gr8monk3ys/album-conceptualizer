"""Command-line interface for Album Conceptualizer."""

import argparse
import sys
from pathlib import Path

from pydantic import ValidationError
from rich.console import Console
from rich.markup import escape
from rich.panel import Panel
from rich.table import Table

from album_conceptualizer import __version__
from album_conceptualizer.models.album import Album


console = Console()


def main() -> None:
    """Main entry point for the CLI."""
    parser = argparse.ArgumentParser(
        description="Album Conceptualizer - RAG-powered concept album ideation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  album-conceptualizer new "My Album"        Create a new album project
  album-conceptualizer export album.json     Export an album to various formats

For more information, visit: https://github.com/gr8monk3ys/album-conceptualizer
        """,
    )

    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # New album command
    new_parser = subparsers.add_parser("new", help="Create a new album project")
    new_parser.add_argument("title", help="Album title")
    new_parser.add_argument("--artist", help="Artist name")
    new_parser.add_argument("--output", "-o", help="Output directory")

    # Export command
    export_parser = subparsers.add_parser("export", help="Export an album")
    export_parser.add_argument("input", help="Input album JSON file")
    export_parser.add_argument(
        "--format",
        "-f",
        choices=["midi", "chordpro", "musicxml", "all"],
        default="all",
        help="Export format",
    )
    export_parser.add_argument("--output", "-o", help="Output directory")

    # Index command (for RAG)
    index_parser = subparsers.add_parser("index", help="Index data for RAG")
    index_parser.add_argument(
        "source",
        choices=["chordonomicon", "lyrics"],
        help="Data source to index",
    )
    index_parser.add_argument("--path", help="Path to data file")
    index_parser.add_argument("--limit", type=int, help="Limit number of items")

    # Version
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")

    args = parser.parse_args()

    if args.command == "new":
        cmd_new(args)
    elif args.command == "export":
        cmd_export(args)
    elif args.command == "index":
        cmd_index(args)
    else:
        # Show welcome message and help
        show_welcome()
        parser.print_help()


def show_welcome() -> None:
    """Display welcome message."""
    console.print(
        Panel.fit(
            "[bold purple]Album Conceptualizer[/bold purple]\n"
            "[dim]RAG-powered concept album ideation system[/dim]",
            border_style="purple",
        )
    )
    console.print()


def _load_album(path: str) -> Album:
    """Read an album JSON file, or print what is wrong with it and exit."""
    try:
        return Album.model_validate_json(Path(path).read_text())
    except FileNotFoundError:
        console.print(f"[red]Error: File not found: {escape(path)}[/red]")
    except ValidationError as exc:
        console.print(f"[red]Error: {escape(path)} is not a valid album file[/red]")
        for error in exc.errors():
            where = ".".join(str(part) for part in error["loc"]) or "file"
            console.print(f"  {escape(where)}: {escape(error['msg'])}")
    sys.exit(1)


def cmd_new(args: argparse.Namespace) -> None:
    """Create a new album project."""
    from album_conceptualizer.models.album_bible import AlbumBible

    console.print(f"[bold]Creating new album: {args.title}[/bold]")

    # Create album
    album = Album(
        title=args.title,
        artist=args.artist,
    )

    # Create album bible
    bible = AlbumBible(
        album_title=args.title,
        artist=args.artist,
        logline="[Enter your one-sentence album concept]",
        synopsis="[Enter your extended synopsis]",
    )

    # Determine output directory
    output_dir = (
        Path(args.output) if args.output else Path.cwd() / args.title.lower().replace(" ", "_")
    )
    output_dir.mkdir(parents=True, exist_ok=True)

    # Save files
    album_path = output_dir / "album.json"
    bible_path = output_dir / "album_bible.json"

    album_path.write_text(album.model_dump_json(indent=2))
    bible_path.write_text(bible.model_dump_json(indent=2))

    console.print(f"[green]Created album project at: {output_dir}[/green]")
    console.print(f"  - {album_path.name}")
    console.print(f"  - {bible_path.name}")


def cmd_export(args: argparse.Namespace) -> None:
    """Export an album to various formats."""
    from album_conceptualizer.export.formats import AlbumExporter, ExportFormat

    console.print(f"[bold]Exporting album from: {args.input}[/bold]")

    album = _load_album(args.input)

    # Determine formats
    if args.format == "all":
        formats = [
            ExportFormat.MIDI,
            ExportFormat.CHORDPRO,
            ExportFormat.MUSICXML,
            ExportFormat.JSON,
        ]
    else:
        format_map = {
            "midi": ExportFormat.MIDI,
            "chordpro": ExportFormat.CHORDPRO,
            "musicxml": ExportFormat.MUSICXML,
        }
        formats = [format_map[args.format]]

    # Export
    output_dir = Path(args.output) if args.output else Path(args.input).parent / "export"
    exporter = AlbumExporter(output_dir=output_dir, artist_name=album.artist)

    results = exporter.export_album(album, formats)

    # Show results
    table = Table(title="Export Results")
    table.add_column("Format", style="cyan")
    table.add_column("Files", style="green")
    table.add_column("Status", style="yellow")

    for fmt, result_list in results.items():
        success_count = sum(1 for r in result_list if r.success)
        total_count = len(result_list)
        status = f"{success_count}/{total_count} succeeded"
        table.add_row(fmt, str(total_count), status)

    console.print(table)

    failures = [r for result_list in results.values() for r in result_list if not r.success]
    if failures:
        console.print(f"\n[red]Some files were not exported to {escape(str(output_dir))}:[/red]")
        for failure in failures:
            console.print(f"  {escape(failure.path.name)}: {escape(failure.message)}")
        sys.exit(1)
    console.print(f"\n[green]Export complete: {output_dir}[/green]")


def cmd_index(args: argparse.Namespace) -> None:
    """Index data for RAG."""
    console.print(f"[bold]Indexing {args.source} data...[/bold]")

    if args.source == "chordonomicon":
        if not args.path:
            console.print("[red]Error: --path required for chordonomicon[/red]")
            sys.exit(1)

        from album_conceptualizer.rag.embeddings import get_embedding_model
        from album_conceptualizer.rag.indexer import ChordProgressionIndexer
        from album_conceptualizer.rag.vector_store import ChromaVectorStore

        console.print("Initializing embedding model...")
        embedding_model = get_embedding_model()

        console.print("Creating vector store...")
        vector_store = ChromaVectorStore(
            collection_name="chord_progressions",
            embedding_model=embedding_model,
            persist_directory=Path("./data/chroma"),
        )

        console.print("Indexing chord progressions...")
        indexer = ChordProgressionIndexer(vector_store, embedding_model)
        ids = indexer.index_from_chordonomicon(args.path, limit=args.limit)

        console.print(f"[green]Indexed {len(ids)} chord progressions[/green]")

    elif args.source == "lyrics":
        if not args.path:
            console.print("[red]Error: --path required for lyrics[/red]")
            sys.exit(1)

        from album_conceptualizer.rag.embeddings import get_embedding_model
        from album_conceptualizer.rag.indexer import LyricsIndexer
        from album_conceptualizer.rag.vector_store import ChromaVectorStore

        album = _load_album(args.path)

        console.print("Initializing embedding model...")
        embedding_model = get_embedding_model()

        console.print("Creating vector store...")
        vector_store = ChromaVectorStore(
            collection_name="lyrics",
            embedding_model=embedding_model,
            persist_directory=Path("./data/chroma"),
        )

        console.print("Indexing lyrics...")
        lyrics_indexer = LyricsIndexer(vector_store, embedding_model)
        result = lyrics_indexer.index_album(album)

        total = sum(len(ids) for ids in result.values())
        console.print(f"[green]Indexed {total} lyrics documents[/green]")


if __name__ == "__main__":
    main()
