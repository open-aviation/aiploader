#!/bin/sh
# The home page of the documentation: the readme, with its links to docs/
# made relative to the documentation.
cd "$(dirname "$0")/.." && sed -e "s#](docs/#](#g" -e "s#](license.md)#](https://github.com/open-aviation/aiploader/blob/main/license.md)#g" readme.md > docs/index.md
