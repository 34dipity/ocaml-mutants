module Core = Ocaml_mutants_core

let dune_subcommands = [ "build"; "runtest"; "test" ]

let names_build_dir argument =
  let name =
    match String.index_opt argument '=' with
    | Some index -> String.sub argument 0 index
    | None -> argument
  in
  List.mem name [ "--build-d"; "--build-di"; "--build-dir" ]

let dune_managed command =
  match Core.Nonempty_argv.to_list command with
  | "dune" :: subcommand :: rest ->
      List.mem subcommand dune_subcommands
      && not (List.exists names_build_dir rest)
  | _ -> false

let resolve command build_dir =
  if dune_managed command then
    match Core.Nonempty_argv.to_list command with
    | "dune" :: subcommand :: rest ->
        "dune" :: subcommand :: "--build-dir" :: build_dir :: rest
    | _ -> assert false
  else Core.Nonempty_argv.to_list command
