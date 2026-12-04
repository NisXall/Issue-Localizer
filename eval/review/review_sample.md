## 1. pallets/flask#4831 (dev)

**Automatically escape text in .svg files**

## Summary

Currently, autoescaping is enabled for all templates ending in `.html`, `.htm`, `.xml` as well as `.xhtml` when using `render_template()` (https://flask.palletsprojects.com/en/2.2.x/templating/).

As SVG files are very similar in nearly all aspects to XML files, `.svg` should also be autoescaped.

## Problem

In this example, trying to insert a title into an SVG to render, an error will occur if the title contains unescaped text such as an ampersand (eg. "TEST & EXAMPLE")

In a `main.svg` template file:

```svg
<svg xmlns='http://www.w3.org/2000/svg'
    xmlns:xlink='http://www.w3.org/1999/xlink' width="250" height="220" viewBox="0 0 250 220">
    <text fill="#ffffff" font-family="Roboto, Segoe UI, Ubuntu, Arial, sans-serif" font-weight="600" font-size="15px">
        {{ title }}
    </text>
</svg>
```

```py
render_template("main.svg", title="TEST & EXAMPLE")
```

![image](https://user-images.githubusercontent.com/20955511/193494832-543cbcba-2c70-454c-bde6-21d296dc5ddf.png)

## Current workarounds

Changing the filename to .xml can be done as a workaround, as well overriding the autoescape option or other methods for toggling autoescape. I' ...[truncated]

- Issue: https://github.com/pallets/flask/issues/4831
- Fix PR: https://github.com/pallets/flask/pull/4840
- Gold files: src/flask/app.py
- Other changed files in PR (tests/docs): 2

---

## 2. pallets/flask#5004 (dev)

**Flask routes to return domain/sub-domains information**

Currently when checking **flask routes** it provides all routes but **it is no way to see which routes are assigned to which subdomain**.

**Default server name:**
SERVER_NAME: 'test.local'

**Domains (sub-domains):**
test.test.local
admin.test.local
test.local

**Adding blueprints:**
app.register_blueprint(admin_blueprint,url_prefix='',subdomain='admin')
app.register_blueprint(test_subdomain_blueprint,url_prefix='',subdomain='test')


```
$ flask routes
 * Tip: There are .env or .flaskenv files present. Do "pip install python-dotenv" to use them.
Endpoint                                                 Methods    Rule
-------------------------------------------------------  ---------  ------------------------------------------------
admin_blueprint.home                                      GET        /home
test_subdomain_blueprint.home                             GET        /home
static                                                    GET        /static/<path:filename>
...
```


**Feature request**
It will be good to see something like below (that will make more clear which route for which subdomain, because now need to go and check configuration).
* ...[truncated]

- Issue: https://github.com/pallets/flask/issues/5004
- Fix PR: https://github.com/pallets/flask/pull/5063
- Gold files: src/flask/cli.py
- Other changed files in PR (tests/docs): 2

---

## 3. encode/httpx#1043 (dev)

**Considering non env-var 'no_proxy' support?**

### Checklist

<!-- Please make sure you check all these items before submitting your feature request. -->

- [x] There are no similar issues or pull requests for this yet.
- [ ] I discussed this idea on the [community chat](https://gitter.im/encode/community) and feedback is positive.

### Is your feature related to a problem? Please describe.

Hey all,

So while looking into an issues with `no_proxy` in Requests (https://github.com/psf/requests/issues/5000) I tried one of the failing cases with HTTPX, and ended up realizing that we don't take into account `no_proxy` in the `proxies={...}` usage. We only account for the `no_proxy`/`NO_PROXY` environment variable.

Eg this will fail as the request will be routed through the proxy:

```python
import httpx

proxies = {'https': 'http://no.where.com', 'no_proxy': 'google.com'}
client = httpx.Client(proxies=proxies)
client.get('https://google.com')  # ConnectError
```

However, this use case is covered by Requests (although with rough edges - see https://github.com/psf/requests/issues/5000).

```python
import os
import requests

os.environ['HTTPS_PROXY']='https://b.r.o.k.e.n.com'
proxies = {'no_proxy': 'goo ...[truncated]

- Issue: https://github.com/encode/httpx/issues/1043
- Fix PR: https://github.com/encode/httpx/pull/1099
- Gold files: httpx/_client.py, httpx/_types.py
- Other changed files in PR (tests/docs): 1

---

## 4. pallets/click#2761 (dev)

**`CliRunner.invoke` doesn't capture `stdout` from `logging`**

This is a revival of https://github.com/pallets/click/issues/2497

I am hitting the issue described in that issue when using CliRunner. It is preventing me from being able to test the stdout and stderr of my click CLI commands.

The previous issue was closed with @davidism saying "Duplicate of existing issues about pretest's logging capture." Since I am unable to comment on that issue, I am creating a new one.

I would love to be pointed at the referenced duplicate issue so I can understand better what the issue and solutions are.

Ideally I would love to see some kind of workaround documented: Is there a way I can use python's builtin `logging` library in a way that would allow CliRunner to capture the output?

- Issue: https://github.com/pallets/click/issues/2761
- Fix PR: https://github.com/pallets/click/pull/3391
- Gold files: src/click/testing.py
- Other changed files in PR (tests/docs): 3

---

## 5. encode/httpx#2883 (test)

**ULR parser percent encoding corrupting query params**

It appears that the url parser is corrupting query params by incorrectly percent encoding them.

I noticed there's [this comment](https://github.com/encode/httpx/blob/0.25.0/httpx/_urlparse.py#L263-L264) which indicates this percent encoding does not accurately follow the spec.

For example if I have a URL with the following query parameter `type=application/pdf` it gets incorrectly encoded to `type=application%2Fpdf` which causes the server to throw an error.

This behavior does not match requests which doesn't corrupt the query params.

Possibly related: #2721 #2723 #2856 #2863 #2864

- Issue: https://github.com/encode/httpx/issues/2883
- Fix PR: https://github.com/encode/httpx/pull/2990
- Gold files: httpx/_urlparse.py
- Other changed files in PR (tests/docs): 1

---

## 6. encode/httpx#2660 (test)

**The `get_environment_proxies` function in _utils.py does not support IPv4, IPv6 correctly**

Hi, I encountered error when my environment `no_proxy` includes IPv6 address like `::1`. It is wrongly transformed into `all://*::1` and causes urlparse error since the _urlparse.py parses the `:1` as port.

![image](https://user-images.githubusercontent.com/26450272/232004919-042f07ff-dd55-4c3c-9e49-91d69c5cf3d6.png)

The `get_environment_proxies` function in **_utils.py** is responsible for parsing and mounting proxy info from system environment.

https://github.com/encode/httpx/blob/4b5a92e88e03443c2619f0905d756b159f9f0222/httpx/_utils.py#L229-L264

For env `no_proxy`, according to [CURLOPT_NOPROXY explained](https://curl.se/libcurl/c/CURLOPT_NOPROXY.html), it should support domains, IPv4, IPv6 and the `localhost`. However, current `get_environment_proxies` function implementation only supports domains correctly as it always adds wildcard `*` in front of the `hostname`. 

To fix this issue, I looked into this repo and suggest handling the `no_proxy` hostnames as domains, IPv4, IPv6 and the `localhost` seperately. I have updated the `get_environment_proxies` function in **_utils.py** and tested it.

Refer to the PR: #2659 

Replies and discussions are welcomed!

- Issue: https://github.com/encode/httpx/issues/2660
- Fix PR: https://github.com/encode/httpx/pull/2659
- Gold files: httpx/_utils.py
- Other changed files in PR (tests/docs): 1

---

## 7. pallets/flask#4989 (dev)

**Add a file mode parameter to flask.Config.from_file()**

Python 3.11 introduced native TOML support with the `tomllib` package. This could work nicely with the `flask.Config.from_file()` method as an easy way to load TOML config files:

```python
app.config.from_file("config.toml", tomllib.load)
```

However, `tomllib.load()` takes an object readable in binary mode, while `flask.Config.from_file()` opens a file in text mode, resulting in this error:

```
TypeError: File must be opened in binary mode, e.g. use `open('foo.toml', 'rb')`
```

We can get around this with a more verbose expression, like loading from a file opened with the built-in `open()` function and passing the `dict` to `app.Config.from_mapping()`:

```python
# We have to repeat the path joining that from_file() does
with open(os.path.join(app.config.root_path, "config.toml"), "rb") as file:
    app.config.from_mapping(tomllib.load(file))
```

But adding a file mode parameter to `flask.Config.from_file()` would enable the use of a simpler expression. E.g.:

```python
app.config.from_file("config.toml", tomllib.load, mode="b")
```

- Issue: https://github.com/pallets/flask/issues/4989
- Fix PR: https://github.com/pallets/flask/pull/4992
- Gold files: src/flask/config.py
- Other changed files in PR (tests/docs): 3

---

## 8. pallets/flask#4188 (dev)

**Add `exclude-patterns` option for werkzeug reloader**

Werkzeug 2.0 has introduced a new parameter `exclude_patterns` to `run_simple`.

It would be great to support this option in flask CLI

- Issue: https://github.com/pallets/flask/issues/4188
- Fix PR: https://github.com/pallets/flask/pull/4189
- Gold files: src/flask/cli.py
- Other changed files in PR (tests/docs): 2

---

## 9. encode/httpx#2536 (test)

**Use percent encoding for spaces in query parameters**

httpx currently encodes spaces in the query parameter using the + sign:

```py
>>> httpx.URL("https://www.example.com", params={"a": "b c"})
URL('https://www.example.com?a=b+c')
```

This causes problems for me described in the linked discussion. Tom's comment:

> However using https://www.example.com/?a=b c in the address bar in various browsers...
>
> Chrome, Safari, and Firefox all switch this out to https://www.example.com/?a=b%20c.
> (Firefox displays "https://www.example.com/?a=b c" but I can see from the "page info" the actual URL it requested.)
> 
> So... we could probably switch to %20, and it might be a marginally better choice. (?)

---

- [x] Initially raised as discussion #2460

- Issue: https://github.com/encode/httpx/issues/2536
- Fix PR: https://github.com/encode/httpx/pull/2543
- Gold files: httpx/_urlparse.py, httpx/_urls.py
- Other changed files in PR (tests/docs): 1

---

## 10. pallets/flask#4605 (dev)

**deprecate `before_first_request`**

While reviewing the consistent use of `setupmethod` for #4571 and #4577, I'm realizing that `before_first_request` should probably be deprecated then removed.

* There's no example use cases in the docs.
* From examples I've seen on Stack Overflow and around the web, it seems to be (mis)used as a setup method, to do something "before the application starts".
* Configuration should be done before _running_ the application, during the actual setup phase. Preferably, it should be done in a factory function.
* It incurs a function call before _every_ request, for something that only happens once. This can be inlined to only incur an `if` check, but it's not ideal.
* It runs before the first request for every _instance_, which is every or almost every time for many process worker implementations, and only once for the dev server (the only thread worker I'm aware of). The `threading.Lock` is not useful for an eventual ASGI implementation.

- Issue: https://github.com/pallets/flask/issues/4605
- Fix PR: https://github.com/pallets/flask/pull/4621
- Gold files: src/flask/app.py, src/flask/blueprints.py
- Other changed files in PR (tests/docs): 4

---

## 11. pallets/click#3384 (test)

**Click 8.3.3 breaks `pytest` when stream `fd` is duplicated**

Starting from Click 8.3.3, I've noticed that it breaks pytest when the standard stream is duplicated with `os.dup2`.

I guess the related change is: https://github.com/pallets/click/pull/3244

I am not sure if this is an expected behaviro of that change, but for me it was a bit surprising behavior, hence reporting.

__Reproducer__

```python
"""
Passes on click <=8.3.2, crashes pytest on click 8.3.3.

    pip install click==8.3.3 pytest
    pytest test_click_fileno_regression.py  # OSError: Illegal seek

    pip install click==8.3.2
    pytest test_click_fileno_regression.py   # passes
"""

import io
import os
import sys

import click
from click.testing import CliRunner


@click.command()
def cmd():
    # Many libraries (build tools, logging tees, subprocess wrappers)
    # use os.dup2 on sys.stdout.fileno() to redirect output at the
    # fd level.
    #
    # On click <=8.3.2, sys.stdout.fileno() inside CliRunner raises
    # UnsupportedOperation.
    #
    # On click 8.3.3, sys.stdout.fileno() returns the original
    # stream's fd
    try:
        stdout_fd = sys.stdout.fileno()
    except io.UnsupportedOperation:
        click.echo("fileno() not available (click <=8.3.2)")
    ...[truncated]

- Issue: https://github.com/pallets/click/issues/3384
- Fix PR: https://github.com/pallets/click/pull/3391
- Gold files: src/click/testing.py
- Other changed files in PR (tests/docs): 3

---

## 12. pallets/click#2522 (dev)

**`CliRunner`: restrict `mix_stderr` influence to `<output>`; keep `<stderr>` and `<stdout>` stable**

Let's start with the current behaviour of `CliRunner` regarding [its `mix_stderr` option](https://click.palletsprojects.com/en/8.1.x/api/#click.testing.CliRunner).

Here is a simple CLI:
```python
from click import command, echo
from click.testing import CliRunner


@command()
def hello():
    echo("1 - Hello world")
    echo("2 - Hello error", err=True)
    echo("3 - Good bye world")
    echo("4 - Good bye error", err=True)


if __name__ == "__main__":

    print("\n*** mix_stderr=True (default) ***\n")
    runner = CliRunner(mix_stderr=True)
    result = runner.invoke(hello)
    print(f"--- <stdout> ---\n{result.stdout}")
    print(f"--- <stderr> ---\n(raises error)\n")
    print(f"--- <output> ---\n{result.output}")

    print("\n*** mix_stderr=False ***\n")
    runner = CliRunner(mix_stderr=False)
    result = runner.invoke(hello)
    print(f"--- <stdout> ---\n{result.stdout}")
    print(f"--- <stderr> ---\n{result.stderr}")
    print(f"--- <output> ---\n{result.output}")

```

When called, the CLI above produces:
```shell-session
$ python ./cli_runner_stderr_test.py

*** mix_stderr=True (default) ***

--- <stdout> ---
1 - Hello world
2 ...[truncated]

- Issue: https://github.com/pallets/click/issues/2522
- Fix PR: https://github.com/pallets/click/pull/2523
- Gold files: src/click/testing.py
- Other changed files in PR (tests/docs): 3

---

## 13. encode/httpx#2794 (test)

**Change the type of `Extensions` from `Mapping` to `MutableMapping`.**

### Discussed in https://github.com/encode/httpx/discussions/2793

<div type='discussions-op-text'>

<sup>Originally posted by **karosis88** July 28, 2023</sup>
I'm working on a library that implements HTTP Caching for httpx and httpcore (it provides transports and connection pools), and I'd like to add an extension that simply indicates whether or not the response was taken from the cache.

Unfortunately, the type of extension is Mapping, so this is an error for mypy.


```python
response = httpx.Response(200)
response.extensions['my_custom_extension'] = 'something'
```

OUTPUT 
```
error: Unsupported target for indexed assignment ("Mapping[Str, Any]")  [index]
```

The solution is to simply change the extension type from `Mapping` to `MutableMapping`, allowing us to add custom extensions after the response has been created.

[See also this pr](https://github.com/karosis88/hishel/pull/4)</div>

---

I believe the only change needed is in the "_models.py" file.

- Issue: https://github.com/encode/httpx/issues/2794
- Fix PR: https://github.com/encode/httpx/pull/2803
- Gold files: httpx/_types.py
- Other changed files in PR (tests/docs): 2

---

## 14. encode/httpx#1833 (dev)

**Some URLs with unescaped query strings cannot resolve relative redirects.**

### Discussed in https://github.com/encode/httpx/discussions/1816

<div type='discussions-op-text'>

<sup>Originally posted by **kangzhang** August 25, 2021</sup>
Hey there, we are running into a crash on httpx and wondering if we could get some help. 

It seems rfc3986 is confused by certain URLs. To reproduce the bug:

```
from httpx import Client
Client().get("https://reason.com/search/?f[author][]=nick-gillespie&q=*&s=-pubdate")
```

It would throw a ResolutionError error about the URL.

Looking into the code, I'm wondering if we should patch this line and also set `query` to `None`: https://github.com/encode/httpx/blob/master/httpx/_models.py#L572

```
base_uri = self._uri_reference.copy_with(fragment=None, query=None)
```

The raw exception message:

```
  File "httpx/_client.py", line 1776, in head
    return await self.request(
  File "httpx/_client.py", line 1481, in request
    response = await self.send(
  File "httpx/_client.py", line 1568, in send
    response = await self._send_handling_auth(
  File "httpx/_client.py", line 1604, in _send_handling_auth
    response = await self._send_handling_redirects(
  File "httpx/_client.py", line  ...[truncated]

- Issue: https://github.com/encode/httpx/issues/1833
- Fix PR: https://github.com/encode/httpx/pull/2252
- Gold files: httpx/_urls.py
- Other changed files in PR (tests/docs): 6

---

## 15. pallets/flask#3898 (dev)

**deprecated and remove `RequestContext.g`, it is `AppContext.g`**

`g` has been stored on `AppContext` since AppContext's introduction in 0.9. We still have a property `g` attached on `RequestContext`. Is there any reason to keep it? Why not switch to `current_app.g`, or just the global `g`?

https://github.com/laggardkernel/flask/commit/a10005bb0d7668d81c64c02051366035ee421367

### Environment

* Python version: 3.8.7
* Flask version: 1.1.2
* Werkzeug version: 1.0.1

- Issue: https://github.com/pallets/flask/issues/3898
- Fix PR: https://github.com/pallets/flask/pull/4342
- Gold files: src/flask/ctx.py
- Other changed files in PR (tests/docs): 1

---

## 16. pallets/click#3417 (test)

**_pipepager mis-detects raw-mode flag, enabling color from any 'r'/'R' substring in $LESS or filename args**

## Summary

`_pipepager` in `src/click/_termui_impl.py` mis-detects whether the user requested raw control characters (`-r`/`-R`) when deciding to enable colored output. Two distinct bugs combine in the same expression (lines ~488–493):

```python
less_flags = f"{os.environ.get('LESS', '')}{' '.join(cmd_params)}"
if not less_flags:
    env["LESS"] = "-R"
    color = True
elif "r" in less_flags or "R" in less_flags:
    color = True
```

### Bug 1 — substring check yields false positives

`"r" in less_flags` matches **any** occurrence of the letter `r`/`R` in either the env var or the CLI args, not just the `-r`/`-R` flag. Concretely:

- `pager.echo_via_pager(..., color=None)` invoked while `$PAGER="less"` and the user runs `less README.md` → enables color (because `README.md` contains `R`).
- `$LESS="--prompt=resume"` (a documented `less` option) → enables color.
- `$LESS="--mouse"` plus `less requirements.txt` → enables color (filename contains `r`).

### Bug 2 — env var and CLI args are concatenated without a separator

The expression `f"{os.environ.get('LESS', '')}{' '.join(cmd_params)}"` joins the env value and the args with no boundary character, so neither half can be parsed  ...[truncated]

- Issue: https://github.com/pallets/click/issues/3417
- Fix PR: https://github.com/pallets/click/pull/3777
- Gold files: src/click/_termui_impl.py
- Other changed files in PR (tests/docs): 2

---

## 17. encode/httpx#1387 (dev)

**httpx does not wrap asyncio.exceptions.TimeoutError as TimeoutException**

### Checklist

<!-- Please make sure you check all these items before submitting your bug report. -->

- [x] The bug is reproducible against the latest release and/or `master`.
- [x] There are no similar issues or pull requests to fix it yet.

### Describe the bug

<!-- A clear and concise description of what the bug is. -->

httpx does not wrap `asyncio.exceptions.TimeoutError` as `TimeoutException`.

the code below raised exception when connecting to proxies failed. 

Code:

```python
import asyncio
import time

import httpx

def fastest_url(urls, **kwargs):
    async def test():
        async with httpx.AsyncClient(**kwargs) as client:

            async def req(url):
                start = time.time()
                try:
                    resp = await client.get(url)
                    resp.raise_for_status()
                except (
                    httpx.TimeoutException,
                    httpx.NetworkError,
                    httpx.HTTPStatusError,
                ) as error:
                    return {
                        "url": url,
                        "cost": float("inf"),
                        "error": error, ...[truncated]

- Issue: https://github.com/encode/httpx/issues/1387
- Fix PR: https://github.com/encode/httpcore/pull/235
- Gold files: httpcore/_backends/asyncio.py
- Other changed files in PR (tests/docs): 0

---

## 18. pallets/click#2644 (dev)

**Click doesn't close file options during shell completion**

Click doesn't close file options during shell completion, which causes a resource warning if a program uses a file option.

For example, I have group like this:

```python
@click.group()
@click.option('--config_file',
              default=CONFIG,
              type=click.File(mode='r'),
              help='help')
@click.pass_context
def cli(ctx, config_file: typing.TextIO):
```

and I get this warning:

```
/Users/grzesiek/Library/Caches/pypoetry/virtualenvs/findata-fetcher-3hK6JJJX-py3.12/lib/python3.12/site-packages/click/shell_completion.py:293: ResourceWarning: unclosed file <_io.TextIOWrapper name='/Users/grzesiek/.config/findata/fetcher.json' mode='r' encoding='UTF-8'>
  completions = self.get_completions(args, incomplete)
```

## Details

I don't come with reproduction steps, but I can give something equally valuable, I can explain how this bug comes to be.

The issue stems from allocating a context in `core.py` outside of a `with` statement during shell completion. Here's a stack-trace of how that happens:

```
  File "/Users/grzesiek/.local/bin/findata-fetcher", line 8, in <module>
    sys.exit(main())
  File "/Users/grzesiek/.local/pipx/venv ...[truncated]

- Issue: https://github.com/pallets/click/issues/2644
- Fix PR: https://github.com/pallets/click/pull/2800
- Gold files: src/click/core.py, src/click/shell_completion.py
- Other changed files in PR (tests/docs): 2

---

## 19. pallets/click#2983 (test)

**Add `help` to argument parameter**

We are now open to a PR for adding a help kwarg to arguments in the same way that there is for options and adjusting the help pages to account for this. 

[Help Pages](https://click.palletsprojects.com/en/stable/documentation/#help-pages)


```
@click.command()
@click.argument('name', help='The name to print')
@click.option('--count', default=1, help='number of greetings')
def hello(name: str, count: int):
    """This script prints hello and a name one or more times."""
    for x in range(count):
        if name:
            click.echo(f"Hello {name}!")
        else:
            click.echo("Hello!")
```

- Issue: https://github.com/pallets/click/issues/2983
- Fix PR: https://github.com/pallets/click/pull/3473
- Gold files: src/click/core.py
- Other changed files in PR (tests/docs): 5

---

## 20. pallets/click#1885 (dev)

**Click 8.0.0 reports many mypy errors**

Version 8.0.0 may have added some type hints that are making mypy complain of the following errors:

* Untyped decorator makes function "X" untyped
* Module has no attribute "X"
* Unsupported target for indexed assignment ("Optional[Any]")

To replicate the bug follow the next steps in a clean virtualenv:

* `git clone https://github.com/lyz-code/drode`
* `cd drode`
* `make install`
* `make mypy # it works without problem with version 7.1.2`
* `pip install -U click`
* `make mypy` returns the following errors:

```
----------------
- Testing mypy -
----------------
mypy src tests
src/drode/entrypoints/cli.py:20: error: Untyped decorator makes function "cli" untyped  [misc]
src/drode/entrypoints/cli.py:20: error: Module has no attribute "group"; maybe "Group"?  [attr-defined]
src/drode/entrypoints/cli.py:21: error: Module has no attribute "version_option"  [attr-defined]
src/drode/entrypoints/cli.py:21: error: Untyped decorator makes function "cli" untyped  [misc]
src/drode/entrypoints/cli.py:22: error: Module has no attribute "option"; maybe "Option"?  [attr-defined]
src/drode/entrypoints/cli.py:22: error: Untyped decorator makes function "cli" untyped  [mis ...[truncated]

- Issue: https://github.com/pallets/click/issues/1885
- Fix PR: https://github.com/pallets/click/pull/1887
- Gold files: src/click/__init__.py, src/click/core.py, src/click/parser.py, src/click/types.py
- Other changed files in PR (tests/docs): 2

---

## 21. pallets/flask#4419 (dev)

**Undocumented dependency on pkg_resources**

The `flask` CLI uses `pkg_resources` (a part of `setuptools`) to detect plugin-provided subcommands, and fails silently when it's not available (see [here](https://github.com/pallets/flask/blob/fdac8a5404e3e3a316568107a293f134707c75bb/src/flask/cli.py#L498)). This isn't usually an issue because most environments will have pip, and therefore setuptools and pkg_resources, installed, but it does cause issues when in a hermetic environment, like Nix (see https://github.com/NixOS/nixpkgs/pull/155245) or a sufficiently fancy Docker container. It would be nice to make the soft dependency explicit, maybe as a setup.py extra, or even make it a hard dependency.

I'm not sure this fully qualifies as a bug, but I don't really know where else to report this, so here it is.

- Issue: https://github.com/pallets/flask/issues/4419
- Fix PR: https://github.com/pallets/flask/pull/4420
- Gold files: src/flask/cli.py
- Other changed files in PR (tests/docs): 2

---

## 22. pallets/click#3362 (test)

**`HelpFormatter.write_usage` breaks options at a hyphen**

If an option containing a hyphen in its name is printed at the line break limit, it’s broken at the hyphen.

### Reproduction

```python
import click

options = [
    "--enable-verbose-logging",
    "--output-file-path",
    "--max-retry-count",
    "--disable-cache-mode",
    "--config-file-location",
    "--user-auth-token",
    "--auto-update-interval",
    "--force-overwrite-existing",
    "--network-timeout-seconds",
    "--debug-trace-enabled",
]

f = click.HelpFormatter(width=65)
f.write_usage("program", " ".join(options))
print(f.getvalue())
```

### Expected output
```
Usage: program --enable-verbose-logging --output-file-path
               --max-retry-count --disable-cache-mode
               --config-file-location --user-auth-token
               --auto-update-interval --force-overwrite-existing
               --network-timeout-seconds --debug-trace-enabled
```

### Actual output
```
Usage: program --enable-verbose-logging --output-file-path --max-
               retry-count --disable-cache-mode --config-file-
               location --user-auth-token --auto-update-interval
               --force-overwrite-existing --network-timeout-
               seconds --debug-trace ...[truncated]

- Issue: https://github.com/pallets/click/issues/3362
- Fix PR: https://github.com/pallets/click/pull/3902
- Gold files: src/click/_textwrap.py, src/click/formatting.py
- Other changed files in PR (tests/docs): 4

---

## 23. encode/httpx#1303 (dev)

**Add `httpx.MockTransport()`**

Based on https://github.com/encode/httpx/blob/8ceb34f48672f89de2458df371e2624659e2c24f/tests/utils.py#L27-L75

Usage:

```python
def handler(request: httpx.Request) -> httpx.Response:
    return httpx.Response(200, json={"hello": "world"})


client = httpx.Client(transport=httpx.MockTransport(handler))
```

Since #1297 and #1293 we're almost at the point where we can have a really nice simple `httpx.MockTransport(handler=...)` implementation, which I think would be worthwhile, given how useful we find it in our own tests, and how it'd help round out the usefulness of the Transport API to our users (and provide a point of demonstration around being able to use `Request`/`Response` models in that context.)

~~The one outstanding bit of work that we still need really is the `.request`+`.arequest` refactoring mentioned in https://github.com/encode/httpx/issues/1274~~

Also worth mentioning that the following all fit together as as a nice related set of enhancements...

* Mount API - #977
* `httpx.HTTPTransport()` - #1302
* `httpx.MockTransport()` - This PR.

So it's *possible* that we ought to aim to release them together, just to bring some extra coherence to eg. ...[truncated]

- Issue: https://github.com/encode/httpx/issues/1303
- Fix PR: https://github.com/encode/httpx/pull/1401
- Gold files: httpx/__init__.py
- Other changed files in PR (tests/docs): 11

---

## 24. pallets/flask#4474 (dev)

**`AppContext.__exit__` type annotation doesn't allow for `None`**

When a context manager exits without an exceptions the arguments to `__exit__` are `None`, but the annotated type doesn't permit that:

https://github.com/pallets/flask/blob/8122973f8a04976bd7f9104eee5d8d36c0d02038/src/flask/ctx.py#L269-L272

I tried to pass the return value of `app_context()` to `ExitStack.enter_context()` and got this message from the Pyright type checker:

```
error: Argument of type "AppContext" cannot be assigned to parameter "cm" of type "AbstractContextManager" in function "enter_context"
    "AppContext" is incompatible with protocol "AbstractContextManager"
      "__exit__" is an incompatible type
        Type "(exc_type: type, exc_value: BaseException, tb: TracebackType) -> None" cannot be assigned to type "(__exc_type: Type[BaseException] | None, __exc_value: BaseException | None, __traceback: TracebackType | None) -> bool | None"
          Parameter 1: type "Type[BaseException] | None" cannot be assigned to type "type"
            Type "Type[BaseException] | None" cannot be assigned to type "type"
          Parameter 2: type "BaseException | None" cannot be assigned to type "BaseException"
            Type "BaseException | None" cannot be  ...[truncated]

- Issue: https://github.com/pallets/flask/issues/4474
- Fix PR: https://github.com/pallets/flask/pull/4488
- Gold files: src/flask/ctx.py, src/flask/testing.py
- Other changed files in PR (tests/docs): 1

---

## 25. encode/httpx#2491 (test)

**AsyncClient.request runtime error: "Attempted to send an sync request with an AsyncClient instance"**

Ran into this issue as well. It was surprising to end up with a `RuntimeError: Attempted to send an sync request with an AsyncClient instance` error, when my actual issue had nothing to do with sync/async (in my case submitting the wrong type by accident through `data` kwarg). It feels like it might be a bug / that the type being submitted could be checked before trying to send the request?

### Discussed in https://github.com/encode/httpx/discussions/2339

<div type='discussions-op-text'>

<sup>Originally posted by **mdlincoln** August 16, 2022</sup>
I need to interact with an API that accepts `DELETE` requests requiring JSON content in the body. Since `AsyncClient`'s shortcut `delete()` method does not allow this, I followed the docs to instead use the `request()` method, but I received an unexpected error. Minimal example:

``` py
import asyncio
from httpx import AsyncClient

async_client = AsyncClient(
    base_url="http://localhost",
)

async def test_request_method():
    async with async_client as ac:
        response = await ac.request(method="DELETE", url="/", content={"foo": "bar"})

asyncio.run(test_request_method())
```

this raises a `RuntimeErr ...[truncated]

- Issue: https://github.com/encode/httpx/issues/2491
- Fix PR: https://github.com/encode/httpx/pull/2495
- Gold files: httpx/_content.py
- Other changed files in PR (tests/docs): 1

---

## 26. pallets/click#3164 (test)

**`click.launch()` does not work for (non local) urls on Windows**

Environment:

- Python version: 3,13
- Click version: 8.3.1
- OS: Windows (11)

click.launch() (precisely: click._termui_impl.open_url()) does not work for (non local) urls on Windows.
e.g. click.launch("http://www.python.org") does not work.

The patch:

```diff
--- click/_termui_impl.py.org	2025-12-03 16:55:34.202910500 +0100
+++ click/_termui_impl.py	2025-12-03 21:44:31.351834200 +0100
@@ -707,7 +707,7 @@
             args.append("")
             args.append(url)
         try:
-            return subprocess.call(args)
+            return subprocess.call(args, shell=True)
         except OSError:
             # Command not found
             return 127
```

- Issue: https://github.com/pallets/click/issues/3164
- Fix PR: https://github.com/pallets/click/pull/3186
- Gold files: src/click/_termui_impl.py
- Other changed files in PR (tests/docs): 1

---

## 27. pallets/flask#5428 (test)

**Secret Key Rotation**

Hi everyone,

I have started working with Flask in the last month and I noticed that there could be an improvement on secret key managment for sessions; specifically I am taking as reference OWASP Top 10 [Cryptographic Failures](https://owasp.org/Top10/A02_2021-Cryptographic_Failures/) on the point where it talks about the importance of proper key managment (that isn't flask responsibility) and rotation.

I saw that there is a closed issue on that topic, however that was from 10 years ago, a lot of time passed so I thought it would be a nice thing pointing that out; I understand that this implies session invalidating when the secret key changes, but I think that this could be a choice left to developers based on security requirements of the specific system, therefore adding more flexibility.

If I am wrong in any way or it isn't feasible I hope that someone can provide me a good explanation about why.

- Issue: https://github.com/pallets/flask/issues/5428
- Fix PR: https://github.com/pallets/flask/pull/5632
- Gold files: src/flask/app.py, src/flask/sessions.py
- Other changed files in PR (tests/docs): 7

---

## 28. pallets/flask#5010 (test)

**Require a non-empty name for Blueprints**

Things do not work correctly if a Blueprint is given an empty name (e.g. #4944).
It would be helpful if a `ValueError` was raised when trying to do that.

- Issue: https://github.com/pallets/flask/issues/5010
- Fix PR: https://github.com/pallets/flask/pull/5014
- Gold files: src/flask/blueprints.py
- Other changed files in PR (tests/docs): 2

---

## 29. pallets/click#1961 (dev)

**Allow for the ability to check whether a Path has an executable bit set**

It would be nice to be able to use click in the scenario where the user might pass in a path to an executable. In the case that a binary is produced in a folder of the same name, this would catch the scenario where the user passes the directory containing the executable instead of the correct `/some/long/path/programname/programname`

This is very straightforward to add: https://github.com/sielicki/click/commit/9cd5150da149fa2bff21208811deac6938acfece

- Issue: https://github.com/pallets/click/issues/1961
- Fix PR: https://github.com/pallets/click/pull/1962
- Gold files: src/click/types.py
- Other changed files in PR (tests/docs): 1

---

## 30. pallets/click#2986 (test)

**Drop `colorama`**

We currently depend on [Colorama](https://github.com/tartley/colorama) on Windows, which converts ANSI formatting codes to equivalent Windows Console commands. However, on Windows >= 10, both the console host and Terminal app [support ANSI](https://learn.microsoft.com/en-us/powershell/module/Microsoft.PowerShell.Core/about/about_ansi_terminals?view=powershell-5.1#ansi-terminal-support):

> On Windows 10 and higher, the Windows Console Host is [xterm](https://wikipedia.org/wiki/Xterm) compatible. The [Windows Terminal](https://www.microsoft.com/p/windows-terminal/9n0dx20hk701) application is also xterm compatible. These terminals support ANSI escape sequences.

[Windows 10 reaches end of support on October 25, 2025.](https://www.microsoft.com/en-us/windows/end-of-support) We drop Python versions within 6 months of end of life, doing the same for Windows seems reasonable.

The last release of Colorama was October 24, 2022. [The year prior, they opened an issue explaining that maintenance was unlikely to move quickly, if it happened at all.](https://github.com/tartley/colorama/issues/300) This hasn't been updated since 2022 either.

Removing colorama would not break Click running on o ...[truncated]

- Issue: https://github.com/pallets/click/issues/2986
- Fix PR: https://github.com/pallets/click/pull/3505
- Gold files: src/click/_compat.py, src/click/termui.py, src/click/utils.py
- Other changed files in PR (tests/docs): 7

---

