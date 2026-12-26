type t = {
  contents : string;
  encoding_errors : int;
  retained_raw_sha256 : string;
}

val normalize : string -> t
(** [normalize raw] replaces each invalid UTF-8 byte with [?].

    The replacement preserves byte offsets and capture limits.

    [retained_raw_sha256] identifies the original bytes. *)

val valid_sha256 : string -> bool
(** [valid_sha256 value] accepts canonical lowercase SHA-256 hex only. *)
