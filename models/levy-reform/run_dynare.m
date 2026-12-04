% run_dynare.m
%
% Runs the model, uk_energy_dsge.mod, four times in Dynare and saves the results to
% ../../validation/dynare/, where the Python solver is checked against them
% (python -I validation/check_dynare.py, run by `python cli.py validate` and by pytest):
%
%   1. Impulse responses, the Bank reacting to the gap from potential (-Dgaprule=1, central) -> irfs_central.csv
%   2. Impulse responses, the Bank reacting to GDP (-Dgaprule=0)                          -> irfs_gdp_rule.csv
%   3. The RO and FiT levies off bills, perfect foresight, income tax paying as it goes
%      (-Dpf=1 -Dgaprule=1; the levy path in levy_path_shocks.mod)                        -> pf_levies.csv
%   4. Cheaper finance, central run, perfect foresight (-Dpf=2 -Dgaprule=1; the path in
%      finance_path_shocks.mod, written by run_cbp.py)                                     -> pf_cheaper_finance.csv
%
% HOW TO RUN (Octave): keep this file, uk_energy_dsge.mod and its includes in the same folder (no spaces
% in the path): build_lag.mod, flex_vars.mod, flex_block.mod, eii_2022.mod, cbp_household_params.mod,
% mix_2030s.mod, supply.mod, retail.mod, switching.mod, energy_2035.mod, decile_params.mod,
% quintile_params.mod, sector_params.mod, finance_path_shocks.mod and levy_path_shocks.mod. cd to that
% folder, then type:
%   run_dynare
% In this repository that folder is models/levy-reform. On Linux, `apt-get install octave dynare` puts
% Dynare on Octave's path; on Windows the script looks in C:/dynare.
%
% Units: deviations from steady state in the model's own units (mostly logs; x100 gives % changes).
% Government variables (bg, def, xfin) are levels in model units.

clear all;

if ~exist('dynare', 'file')
  d = dir('C:/dynare/*');
  d = d([d.isdir] & ~ismember({d.name}, {'.', '..'}));
  if isempty(d)
    error('Dynare not found. Run: addpath C:/dynare/<your version>/matlab');
  end
  names = sort({d.name});
  addpath(fullfile('C:/dynare', names{end}, 'matlab'));
  fprintf('Added Dynare from C:/dynare/%s/matlab\n', names{end});
end

cd(fileparts(mfilename('fullpath')));
outdir = fullfile('..', '..', 'validation', 'dynare');
if ~exist(outdir, 'dir'), mkdir(outdir); end

irf_runs = {{'-Dgaprule=1', 'irfs_central.csv'}, {'-Dgaprule=0', 'irfs_gdp_rule.csv'}};
for r = 1:numel(irf_runs)
  clear -global
  eval(sprintf('dynare uk_energy_dsge %s nograph noclearall', irf_runs{r}{1}));
  file = fullfile(outdir, irf_runs{r}{2});
  fid = fopen(file, 'w');
  fprintf(fid, 'shock,variable,quarter,value\n');
  f = fieldnames(oo_.irfs);
  for i = 1:numel(f)
    for j = 1:numel(M_.exo_names)
      sh = M_.exo_names{j};
      n = numel(sh);
      if numel(f{i}) > n + 1 && strcmp(f{i}(end-n+1:end), sh)
        v = f{i}(1:end-n-1);
        x = oo_.irfs.(f{i});
        for t = 1:numel(x)
          fprintf(fid, '%s,%s,%d,%.10g\n', sh, v, t, x(t));
        end
        break;
      end
    end
  end
  fclose(fid);
  fprintf('Saved %s\n', file);
end

report = {'ye', 'c', 'I', 'h', 'w', 'pe', 'peh', 'qe', 'pcdot4', 'rg', 'bg', 'psnb', 'xinc', ...
          'cq_1', 'cq_10', 'ydq_1', 'ydq_10', 'q_1', 'q_2', 'q_3', 'X_1', 'X_2', 'X_3', ...
          'hne_1', 'hne_2', 'hne_3', 'klc', 'qg', 'pw', 'pgh', 'pgb'};
pf_runs = {{'-Dpf=1 -Dgaprule=1', 'pf_levies.csv'}, {'-Dpf=2 -Dgaprule=1', 'pf_cheaper_finance.csv'}};
for r = 1:numel(pf_runs)
  clear -global
  eval(sprintf('dynare uk_energy_dsge %s nograph noclearall', pf_runs{r}{1}));
  file = fullfile(outdir, pf_runs{r}{2});
  fid = fopen(file, 'w');
  fprintf(fid, 'variable,quarter,value\n');
  T = size(oo_.endo_simul, 2) - 2;   % first column is the initial period, last the terminal one
  for i = 1:numel(report)
    k = find(strcmp(M_.endo_names, report{i}));
    for t = 1:T
      fprintf(fid, '%s,%d,%.10g\n', report{i}, t, oo_.endo_simul(k, t + 1));
    end
  end
  fclose(fid);
  fprintf('Saved %s\n', file);
end
fprintf('Now run: python -I validation/check_dynare.py\n');
