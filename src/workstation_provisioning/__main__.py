"""Allow running the CLI with ``python -m workstation_provisioning``."""

import sys

from workstation_provisioning.cli import main

if __name__ == "__main__":
    sys.exit(main())
