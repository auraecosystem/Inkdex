# Sharing the index (/docs/inkdex/guides/sharing-the-index)



Building an index from scratch reads every file. Starting from an existing one only extracts what changed. Two ways to reuse one: your CI's cache, or `inkdex push` / `inkdex pull`.

## In your CI's cache [#in-your-cis-cache]

Cache the `.inkdex/` folder between runs, keyed on the branch, falling back to the main branch's. In GitHub Actions:

```yaml
      - run: echo "INKDEX_VERSION=$(inkdex --version | cut -d' ' -f2)" >> "$GITHUB_ENV"
      - uses: actions/cache@v4
        with:
          path: .inkdex
          key: inkdex-${{ env.INKDEX_VERSION }}-${{ github.ref_name }}-${{ github.sha }}
          restore-keys: |
            inkdex-${{ env.INKDEX_VERSION }}-${{ github.ref_name }}-
            inkdex-${{ env.INKDEX_VERSION }}-main-
```

Keep the inkdex version in the key: an index written by a newer inkdex is refused by an older one. The [GitHub Action](/docs/github-action) does this for you.

## As one file: `inkdex push` / `inkdex pull` [#as-one-file-inkdex-push--inkdex-pull]

To share the index beyond one CI cache (other pipelines, developers' machines), save it as one file, to a path or to S3 (AWS, Cloudflare R2, MinIO…):

```bash
inkdex push s3://my-bucket/inkdex/main.pack    # every snapshot, in one file
inkdex pull s3://my-bucket/inkdex/main.pack    # into the current repository
inkdex push /mnt/share/shop.pack               # or a path
```

<Mermaid
  chart="flowchart LR
  main[&#x22;CI on main<br/>inkdex index<br/>inkdex push&#x22;] -->|main.pack| bucket[(&#x22;S3 bucket&#x22;)]
  bucket -->|inkdex pull| pr[&#x22;CI on a pull request<br/>only the changes are read&#x22;]
  bucket -->|inkdex pull| dev[&#x22;A developer's clone&#x22;]"
/>

* The index works wherever it is pulled, whatever path it was pushed from.
* `pull` does not replace an index already there without `--force`.
* S3 reads the AWS CLI's variables: `AWS_ACCESS_KEY_ID`, `AWS_SECRET_ACCESS_KEY`, `AWS_SESSION_TOKEN`, `AWS_REGION` (`auto` for R2) and `AWS_ENDPOINT_URL` (any provider other than AWS).

A pipeline that restores the main branch's index, indexes the pull request's base and head, and saves the index only from `main`:

```yaml
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0                       # the base commit must be there
      - name: Restore the index
        run: inkdex pull s3://my-bucket/inkdex/main.pack || inkdex init
      - name: Index and compare
        run: |
          inkdex index --commit ${{ github.event.pull_request.base.sha || 'HEAD' }}
          inkdex index
      - name: Save main's index
        if: github.ref == 'refs/heads/main'
        run: inkdex gc --keep 20 && inkdex push s3://my-bucket/inkdex/main.pack
```

<Callout type="warn">
  An index decides what your pipeline reports. Pull only what your own pipeline pushed, and keep the bucket's write credentials out of jobs that run code from forks.
</Callout>

## Keeping it small [#keeping-it-small]

```bash
inkdex gc --keep 10 --keep-refs 'main,v*' --vacuum
```

`gc` removes old snapshots and what only they used. It never removes tags, annotations or history. `inkdex snapshot pin REF` keeps one snapshot whatever `gc` does.
