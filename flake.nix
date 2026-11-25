{
  description = "Whatsapp Bot that updates blogs";

  inputs = {
    nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";
  };

  outputs =
    {
      self,
      nixpkgs,
      ...
    }:
    let
      system = "x86_64-linux";
    in
    {
      devShells."${system}".default =
        let
          pkgs = import nixpkgs {
            inherit system;
            config.allowUnfree = true;
          };
        in
        pkgs.mkShellNoCC {

          allowUnfree = true;
          packages = with pkgs; [
            python314Packages.fastapi
            python314Packages.requests
            # python314Packages.httpx
            # python314Packages.pytest
            # python314Packages.uvicorn
            python314Packages.uv
            ngrok
          ];

          shellHook = ''
            set -o vi
            source ./.venv/bin/activate
            ## add a feature here where it creates the tmux pane too, and with nix develop
          '';
        };
    };
}
