{
  description = "docs.albertobarradas.com — projects & docs gallery (generated from site.toml)";

  inputs.nixpkgs.url = "github:NixOS/nixpkgs/nixos-unstable";

  outputs = { self, nixpkgs }:
    let
      systems = [ "x86_64-linux" "aarch64-linux" "x86_64-darwin" "aarch64-darwin" ];
      forAll = f: nixpkgs.lib.genAttrs systems (system: f system nixpkgs.legacyPackages.${system});
    in
    {
      # `nix build` -> ./result is the deployable static site (index.html + assets + kbs + CNAME).
      packages = forAll (system: pkgs: {
        default = pkgs.runCommand "docs-albertobarradas" { nativeBuildInputs = [ pkgs.python3 ]; } ''
          python3 ${self}/generate.py ${self} "$out"
        '';
      });

      # `nix develop` -> python3 for running generate.py by hand.
      devShells = forAll (system: pkgs: {
        default = pkgs.mkShell {
          packages = [ pkgs.python3 ];
          shellHook = ''echo "docs gallery — run:  python3 generate.py . result"'';
        };
      });

      formatter = forAll (system: pkgs: pkgs.nixpkgs-fmt);
    };
}
