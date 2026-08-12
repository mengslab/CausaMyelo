# Local 3D molecular viewer

The beta UI contains a dependency-free local PDB viewer implemented in the shipped application bundle. It:
- parses ATOM/HETATM coordinates from returned PDB artifacts;
- centers/scales coordinates in the browser;
- supports drag rotation and wheel zoom;
- does not require a CDN or external visualization service;
- loads structures only from CausaMyelo run artifacts exposed by `/genai-files`.

The viewer is an inspection surface, not a structural validation method. Model-specific confidence and quality metrics remain separate evidence fields.
