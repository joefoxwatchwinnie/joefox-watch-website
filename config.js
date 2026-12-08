module.exports = {
  port: process.env.PORT || 3000,
  sessionSecret: process.env.SESSION_SECRET || 'joefox-cms-secret-2026-change-in-production',
  uploadDir: './data/uploads',
  maxFileSize: 10 * 1024 * 1024, // 10MB
  admin: {
    defaultUsername: 'admin',
    defaultPassword: 'joefox2026'
  }
};
