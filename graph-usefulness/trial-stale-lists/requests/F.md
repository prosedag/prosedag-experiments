`docs/` holds the documentation of Laravel, a framework for web applications. Please make this change, directly in the files.

Laravel can now send mail through SparkPost.

- `docs/mail.md`: add a section "SparkPost Driver" after the one on the Mandrill driver, in the same style. One has to install Guzzle, set the `driver` option in `config/mail.php` to `sparkpost`, and have this in `config/services.php`: an entry `sparkpost` with the key `secret`.
