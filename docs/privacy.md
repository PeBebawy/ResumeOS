# Privacy and release review

## Local use

ResumeOS reads the files named on the command line and writes to the selected output or terminal. The toolkit has no network calls. You control access to your local workspace and any model, scheduler, or cloud storage you use with it.

Keep real profiles, achievement banks, job records, tracker rows, drafts, credentials, and posting URLs with tokens outside a public repository. The default `private/` folder is ignored by Git. Git ignore rules are a convenience for local work. Share a copy from a reviewed release archive.

## Build and verify the release

From a clean source folder, run the following. Choose a fresh ZIP destination.

```sh
python -B -m unittest discover -s tests -v
python -B -m resumeos.privacy pack . ../ResumeOS-v1.1.0.zip
python -B -m resumeos.privacy verify ../ResumeOS-v1.1.0.zip
```

The packer includes only files on its explicit allowlist. It normalizes ZIP timestamps and file permissions and verifies the exact generated archive. The verifier rejects extra members, modified archive metadata, unsafe member types, non-synthetic external URLs or email domains, common credential formats, local user paths, and international phone patterns. It scans the nested Excel XML and requires the fingerprint of the reviewed blank workbook. An intentional tracker revision needs a fresh review and an updated fingerprint in `resumeos/privacy.py`.

Optionally keep a separate UTF-8 denylist with one private identifier per line. Use full names or distinctive phrases to reduce false positives. Provide its path before the subcommand.

```sh
python -B -m resumeos.privacy --denylist ../private-identifiers.txt verify ../ResumeOS-v1.1.0.zip
```

The verifier prints the affected file and the category of a finding. Review allowlisted text and examples for names, previous employers, personal career facts, and private URLs. Pattern scanning cannot recognize all identifying facts by context. Check the blank tracker visually and compare the reported ZIP SHA-256 with the package you intend to share.

If publishing later, review the destination account or organization and the identity shown in commits, releases, and profile metadata. The archive is a portable set of files with no Git history. Publishing it or committing its contents is a separate action.

## Staged changes

From the repository root, stage only reviewed public files. Run
`python -B -m resumeos.privacy --denylist ../private-identifiers.txt index`
to inspect the Git index, including unchanged tracked files. The check rejects unexpected files and links. Keep the denylist outside the repository. Review the staged diff and check the author and committer identity separately. Use a public alias and a verified no-reply address. This check cannot inspect remote history, branches, issues, profile settings or copies that others have made.
