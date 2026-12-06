const awsConfig = {
  Auth: {
    Cognito: {
      userPoolId: 'ap-south-1_IPbWcjswi', // e.g., ap-south-1_xxxxxxxxx
      userPoolClientId: '7j5oi2eond6lt6b2oje2i5qd5i', // e.g., 1a2b3c4d5e6f7g8h9i0j1k2l3m
      loginWith: {
        email: true,
      },
    }
  },
  API: {
    baseUrl: 'https://64v6xjh3r6.execute-api.ap-south-1.amazonaws.com' // e.g., https://xxxxxxxxxx.execute-api.ap-south-1.amazonaws.com
  }
};

export default awsConfig;
