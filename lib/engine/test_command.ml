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

let private_target build_dir argument =
  let path =
    if Sys.win32 then
      String.map (function '\\' -> '/' | byte -> byte) argument
    else argument
  in
  let redirect prefix =
    let start = String.length prefix - 1 in
    build_dir ^ String.sub argument start (String.length argument - start)
  in
  if String.starts_with ~prefix:"_build/" path then redirect "_build/"
  else if String.starts_with ~prefix:"./_build/" path then redirect "./_build/"
  else argument

let resolve command build_dir =
  if dune_managed command then
    match Core.Nonempty_argv.to_list command with
    | "dune" :: subcommand :: rest ->
        "dune" :: subcommand :: "--build-dir" :: build_dir
        :: List.map (private_target build_dir) rest
    | _ -> assert false
  else Core.Nonempty_argv.to_list command
