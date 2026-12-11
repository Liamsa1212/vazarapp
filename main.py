"""Entrypoint for running the VazarApp local API server."""

from __future__ import annotations

import logging
import uvicorn

from app import bis_app, config


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    uvicorn.run(bis_app, host=config.host, port=config.port)


if __name__ == "__main__":
    main()
