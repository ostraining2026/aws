User Pool ID (e.g., ap-south-1_xxxxxxxxx) - ap-south-1_IPbWcjswi
App Client ID (e.g., 1a2b3c4d5e6f7g8h9i0j1k2l3m) - 7j5oi2eond6lt6b2oje2i5qd5i
Cognito Domain (User Pool -> Branding -> Domain) - https://ap-south-1ipbwcjswi.auth.ap-south-1.amazoncognito.com

aws s3 sync build/ s3://<your-frontend-bucket-name> --delete --exclude "images/*"
aws s3 sync build/ s3://ecommerce-frontend-unique-name > --delete --exclude "images/*"
d3ph3sg3148osx.cloudfront.net