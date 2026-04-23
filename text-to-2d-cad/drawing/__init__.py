"""Drawing package.

Keep package import side effects small so renderer-only imports do not pull in
the parser package on Python versions that still have a built-in parser module.
"""

