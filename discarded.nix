{
  ### discarded cause it was slowing development cause of all the downloading
  description = "Whatsapp Bot that updates blogs";

  inputs = {
    nixpkgs.url = "path:/etc/nixos"; # better to fix thislter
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
