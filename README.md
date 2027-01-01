<img src="./assets/logo/shallette.svg" alt="" width="100" align="left">

# Shallette

An independent desktop browser built on Gecko. Organise tabs into workspaces, keep favourites in the sidebar and open two pages side by side.

[Development](#development) · [Artwork](#artwork) · [Contributing](.github/CONTRIBUTING.md) · [Security](.github/SECURITY.md)

<br clear="left">

## Development

The desktop browser is in development. This repository holds the Shallette source layer and build tools. There is no public release yet. Use a disposable profile for testing.

The [earlier experiments](https://github.com/S-I-L-S/Shallette/tree/044a3b82e8b11d96dea2ce54f7899c155947e6f4) remain available in the project history.

## Artwork

The orange portrait is the application icon. A separate drawing keeps it readable at 32 pixels and below. The settings sidebar starts with the page title.

Edit the [main](assets/logo/shallette.svg) and [small](assets/logo/shallette-small.svg) SVGs, then run `sh tools/icons.sh` with librsvg and Zig 0.14.1 to regenerate the PNG, ICO and ICNS files.
